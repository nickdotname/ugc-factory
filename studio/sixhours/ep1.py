"""Episode 1: their hands only tell the truth. One function a shot (named in episodes.py): f(c) -> a float picture.
c: t since the shot began, u 0..1 through it, T the film's clock, w0(word) when it is said (from the shot's start), say(who) how open a mouth is.
`real` shots are grey and hold still; everything else is inside their heads: rings, colour, beards."""
from .art import *

P = PEOPLE; MOURN = [dict(P[n], coat='#3A3148', shirt=q) for n, q in (('aunt', '#3A3148'), ('old', CREAM), ('pal', '#3A3148'), ('dad', CREAM), ('tall', '#3A3148'), ('man', CREAM))]
TOMATO, TEAL, ROSE, SKY, MUST, NIGHT = ['#F0563A', '#F7803C', '#FBB040'], ['#0F8790', '#17A29C', '#45BFAE'], ['#DE7F99', '#EC9FAE', '#F6C4BE'], ['#6FBAD2', '#93CEDC', '#BFE3E0'], ['#E9A72C', '#F3BD45', '#F8D272'], ['#3B4C9B', '#4A62B3', '#6A86CB']
hin = lambda t, a, d=.25: back(ramp(t, a, a + d)); BEARD = .55


# ---- the real funeral ------------------------------------------------------------------------------------------------
def speaker(p, x, y, s, t, on=1.):
    with p.at(x, y, 0, s):
        limb(p, [(0, 180), (0, 420)], 20, '#5B4D60'); box(p, -92, -170, 184, 350, '#4A4152', 26); [oval(p, 0, b, r, r, '#8E8496', 8) for b, r in ((-86, 48), (62, 74))]; [p.oval(0, b, r, r).fill(INK) for b, r in ((-86, 18), (62, 28))]
    for i in range(3): u = (t * .5 + i / 3) % 1; note(p, x - 70 + 60 * i + 20 * sin(t * 2 + i), y - 190 * s - 190 * u, (.34 + .25 * on) * sin(pi * u) + .01, CREAM, 10 * sin(t * 2 + i))


def lily(p, x, y, a, s=1.):
    with p.at(x, y, a, s):
        limb(p, [(0, 230), (10, 110), (0, 0)], 15, '#5FA35A', 7)
        for b in (-2.8, -2.2, -1.57, -.95, -.35): shape(p, [(0, 0), (40 * cos(b) - 30 * sin(b), 40 * sin(b) + 30 * cos(b)), (128 * cos(b), 128 * sin(b)), (40 * cos(b) + 30 * sin(b), 40 * sin(b) - 30 * cos(b))], '#FFFDF2', 7)
        p.oval(0, -20, 15, 24).both('#F6B63C', INK, 5)


def chapel(p, t, talk=0., pr=True, music=1.):
    p.box(-300, -300, 1700, 1600).fill('#E9D9BE'); [p.box(-300 + 150 * i, -300, 75, 1600).fill('#E1CEB0') for i in range(12)]; p.box(-300, 1130, 1700, 1300).fill('#8A6A5C'); p.poly([(-300, 1130), (1400, 1130)], False).line(INK, 11)
    box(p, 60, 350, 290, 350, '#C99A3A', 24); box(p, 88, 378, 234, 294, '#A9C3B0', 12)
    with p: p.box(88, 378, 234, 294, 12).clip(); person(p, t, 205, 520, .52, P['gran'], mood=.7, lid=.1, still=True)
    p.box(88, 378, 234, 294, 12).line(INK, 9); speaker(p, 930, 640, .86, t, music); [lily(p, x, 850 - 24 * (i % 2), a, .8) for i, (x, a) in enumerate(((90, -16), (190, 6), (890, -6), (985, 14)))]
    if pr:
        person(p, t, 560, 600, .84, PRIEST, open_=talk, mood=.1, look=(0, .3), lid=.2, tilt=2.5 * sin(t * 2.2) * (talk > .05), still=True)
    box(p, 60, 880, 960, 260, '#9A6236', 60); box(p, 30, 836, 1020, 88, '#B4763F', 44); [box(p, 190 + 290 * i, 1000, 130, 26, '#D8B24A', 12, 6) for i in range(3)]


def pair(f, t, y=1080, s=.98, d=262, r={}, b={}, still=False, hold=None, x=540):
    """The two of them, side by side."""
    for sg, c, q in ((-1, RED, r), (1, BLUE, b)):
        person(f, t, x + sg * d, y + (0 if sg < 0 else 14), s, c, **dict(dict(still=still, seed=sg), **q))


def sipcup(f, t, sg, y, up, s=1., d=262, x=540, col='#3A3148', skin=None, y0=1080):
    """A cup and the hand that lifts it: up 0 at the chest .. 1 at the lips."""
    cx, cy = x + sg * d, y0; X, Y = cx + 10, lerp(cy + 400 * s, cy + 128 * s, up); arm(f, t, (cx + 210 * s, cy + 520 * s), (X + 118 * s, Y + 66 * s), 100 * s, col, -110 * s, CREAM, s=.55 * s, rot=-38, flip=-1, c=skin, pose='fist', face=False, wig=0); cup(f, t, X, Y, .92 * s, -14 * up, up < .5)


def funeral(c):
    s = Shot(c.T, 0, 1.0 + .03 * c.u); t = c.T; chapel(s.place, t, c.say('priest')); f = s.front
    for x, m in ((30, 0), (1060, 1)): person(f, t, x, 960, .62, MOURN[m], mood=-.6, look=(.6 if x < 500 else -.6, .1), still=True, seed=x)
    q = c.w0('speech'); lk = ease(ramp(c.t, q, q + .25)); pair(f, t, r=dict(look=(.8 * lk, -.5 * (1 - lk)), wide=.5 * lk, mood=-.4 * lk), b=dict(look=(-.8 * lk, -.5 * (1 - lk)), wide=.5 * lk, mood=-.4 * lk), still=True)
    return grey(s.done(MUST, breathe=0))


def pour(c):
    s = Shot(c.T, 0, 1.0 + .05 * c.u); t = c.T; p = s.place; f = s.front; p.box(-300, -300, 1700, 1400).fill('#E9D9BE'); [p.box(-300 + 150 * i, -300, 75, 1400).fill('#E1CEB0') for i in range(12)]; p.box(-300, 1080, 1700, 1400).fill('#F3EFE6'); p.poly([(-300, 1080), (1400, 1080)], False).line(INK, 11)
    [p.box(-300, 1130 + 150 * i, 1700, 40).fill('#C9B9AE') for i in range(6)]
    pot(f, t, 215, 960, .84, '#A9C3B0', 'TEA'); on = ramp(c.t, .72, .92) * (1 - ramp(c.t, c.d - .35, c.d - .1)); q = ease(ramp(c.t, .5, .8)); x, y = lerp(700, 760, q), lerp(960, 810, q)
    for i, (cx, col) in enumerate(((430, '#DE342C'), (690, '#2C96EE'))): cup(f, t, cx, 1290, 1.12, 0, steam=on > .6 or i == 0); f.poly([(cx - 40, 1398), (cx + 40, 1398)], False).line(col, 16)
    if on > 0: sx, sy = 490, 812; f.soft([(sx, sy), (sx - 26, sy + 190), (440, lerp(sy + 30, 1222, on))], False).line(INK, 40); f.soft([(sx, sy), (sx - 26, sy + 190), (440, lerp(sy + 30, 1222, on))], False).line('#B4552A', 22)
    pot(f, t, x, y, .98, '#B98AA0', 'WRONG TEA', -26 * q, '#FFD84A'); a = (1330, lerp(1330, 1150, q)); arm(f, t, a, (x + 352, y + lerp(60, -90, q)), 118, '#3A3148', -40, '#96D6FF', s=.62, rot=-66, flip=-1, c=BLUE['skin'], pose='fist', face=False, wig=0)
    return grey(s.done(MUST, breathe=0), .85)


def sip(c):
    """Both of them drink it."""
    t = c.T; up = ease(ramp(c.t, .0, .3)); s = Shot(t, 0, 1.0 + .03 * c.u); chapel(s.place, t); f = s.front; g = dict(look=(0, .8), lid=.1 + .45 * up); pair(f, t, 1010, 1.08, 262, g, g, still=True)
    for sg, n in ((-1, RED), (1, BLUE)): sipcup(f, t, sg, 0, up, 1.08, skin=n['skin'], y0=1010)
    return grey(s.done(MUST, breathe=0))


def melt(c):
    """Then it works."""
    t = c.T; w = c.w0('something'); q = ramp(c.t, w + .25, c.d); up = 1 - ease(ramp(c.t, w - .12, w + .2)); trip = q > .12
    s = Shot(t, 0, 1.0 + .10 * ease(q)); chapel(s.place, t, 0, True, 1 - q); f = s.front
    pair(f, t, 1010, 1.08, 262, dict(open_=c.say('red'), look=(.7 * (1 - up), .8 * up), trip=trip, wide=ease(q * 2), lid=.1 + .3 * up, mood=-.3), dict(look=(-.4 * (1 - up), .8 * up), trip=q > .3, wide=ease(q * 2 - .4), lid=.1 + .3 * up, mood=-.2), still=not trip)
    for sg, n in ((-1, RED), (1, BLUE)): sipcup(f, t, sg, 0, up, 1.08, skin=n['skin'], y0=1010)
    a = grey(s.done(MUST, breathe=0), 1 - ease(q * 1.6)); return drip(a, t, ease(q))


# ---- inside ----------------------------------------------------------------------------------------------------------
def far_notes(p, t, n=3, size=.5, x0=1180, y0=420, x1=560, y1=700):
    """The song arriving from up right, where the funeral is."""
    for i in range(n): u = (t * .38 + i / n) % 1; note(p, lerp(x0, x1, u), lerp(y0, y1, u) + 34 * sin(t * 3 + i * 2), size * sin(pi * u) ** .7 + .01, CREAM, 12 * sin(t * 2 + i))


def days(c):
    """Four days, half a second each; only the beards notice."""
    s = Shot(c.T, 0, 1.0 + .12 * c.u); t = c.T; n = min(3, int(c.u * 4)); v = c.u * 4 - n; b = BEARD * (n + min(1, v * 3)) / 4; f = s.figs; tilt = 9 * sin(t * 2.2); pair(f, t, 960 + 14 * sin(t * 2), 1.0, 262, dict(trip=1, wide=1 - .22 * n, lid=.05 + .14 * n, beard=b, tilt=tilt, mood=-.1 * n), dict(trip=1, wide=1 - .22 * n, lid=.05 + .14 * n, beard=b, tilt=-tilt, mood=-.1 * n))
    with s.front.at(540, 530, -3, .8 + .2 * back(clamp(v * 4))): title(s.front, 'DAY %d' % (n + 1), 0, 0, 230, '#FFD84A')
    return s.done(TOMATO, wide=95, speed=.9)


IN = dict(trip=1, beard=BEARD, lid=.16)
def close(c, n, cols, y=930, s=1.62, x=540, notes=True, **kw):
    """One of them, near."""
    S = Shot(c.T, 0, 1.0 + .07 * c.u); person(S.figs, c.T, x, y, s, n, open_=c.say(n['who']), **dict(IN, **kw))
    if notes: far_notes(S.place, c.T, 2, .55)
    return S, (lambda **k_: S.done(cols, **k_))


def howlong(c): return close(c, BLUE, TEAL, 1040, 1.45, look=(-.7, .1), mood=-.3, wide=.4, notes=False)[1]()
def fourdays(c): return close(c, RED, MUST, look=(0, .1), mood=-.2, lid=.34, notes=False)[1]()


def outside(c):
    """Nothing has happened out here: the same second, the cups still at their lips."""
    s = Shot(c.T, 0, 1.0 + .05 * c.u); t = c.T; chapel(s.place, t, 0.); f = s.front
    for x, m in ((30, 0), (1060, 1)): person(f, t, x, 960, .62, MOURN[m], mood=-.6, look=(.6 if x < 500 else -.6, .1), still=True, seed=x)
    pair(f, t, r=dict(lid=.55, look=(0, .7)), b=dict(lid=.55, look=(0, .7)), still=True); [sipcup(f, t, sg, 0, 1, .98, skin=n['skin']) for sg, n in ((-1, RED), (1, BLUE))]
    with s.front.at(540, 1572, 0, hin(c.t, .15)): title(s.front, 'out here: %d seconds' % c.since, 0, 0, 80, '#FFFFFF', WORDS, 24)
    return grey(s.done(MUST, breathe=0))


def two(c, cols, r={}, b={}, y=1000, s=.98, zoom=.06, d=262):
    S = Shot(c.T, 0, 1.0 + zoom * c.u); pair(S.figs, c.T, y, s, d, dict(dict(IN, open_=c.say('red')), **r), dict(dict(IN, open_=c.say('blue')), **b)); return S, (lambda **k_: S.done(cols, **k_))


def listen(c):
    """The rings come from where the song is."""
    q = ease(ramp(c.t, .1, .4)); S, done = two(c, NIGHT, dict(look=(.8 * q, -.8 * q), tilt=7 * q), dict(look=(.8 * q, -.8 * q), tilt=7 * q, wide=.5)); far_notes(S.front, c.T, 4, .8, 1140, 400, 420, 640); return done()


def plan(c):
    S, done = two(c, NIGHT, dict(look=(.8, -.4), mood=.3), dict(look=(-.6, 0), mood=.3)); far_notes(S.front, c.T, 4, .8, 1140, 400, 420, 640); return done()


def wrote(c): return two(c, TEAL, dict(look=(.2, .1), lid=.1), dict(look=(-.9, 0), mood=.1), 1000, 1.1, d=250)[1]()
def course(c): return close(c, RED, MUST, look=(.5, 0), mood=.5, lid=.1)[1]()


def tell(c, n, who, text, cols, side, face):
    """His own hand comes up beside his face and says it."""
    S = Shot(c.T, 0, 1.0 + .06 * c.u); t = c.T; f = S.figs; q = hin(c.t, -.05, .28); x = 540 - side * 170; person(f, t, x, 900, 1.35, n, **dict(IN, look=(side * .9 * q, .3), wide=.9 * q, lid=.05, mood=-.6))
    arm(f, t, (540 + side * 330, 2050), (540 + side * 245, lerp(2150, 1420, q)), 165, n['coat'], side * 60, CREAM, s=1.35, rot=side * 4, flip=side, c=n['skin'], pose='open', open_=c.say(who), mood=face, look=(-side * .5, -.2), seed=3)
    bubble(S.front, t, text, 540 + side * 60, 525, 124, (side * 150, 440), ramp(c.t, 0, .16), 760); return S.done(cols)


def didnot(c): return tell(c, RED, 'redhand', 'HE DID NOT', TOMATO, 1, .1)
def didyou(c): return close(c, RED, MUST, look=(.9, 0), mood=-.4, lid=.1)[1]()
def obviously(c): return close(c, BLUE, TEAL, 1040, 1.45, look=(-.5, 0), mood=.6, lid=.1)[1]()
def alsono(c): return tell(c, BLUE, 'bluehand', 'ALSO NO', ROSE, -1, .1)


def hands4(f, t, y=1330, q=1., s=.72, look=None, pose='open', rot=None, op=(0, 0, 0, 0), mood=.1):
    for i, (x, n, sg, x0) in enumerate(((118, RED, -1, 60), (420, RED, 1, 500), (660, BLUE, -1, 590), (962, BLUE, 1, 1020))):
        arm(f, t, (x0, 1760), (x, lerp(2100, y + 20 * (i % 3 == 1), clamp(q * 1.0, 0, 1.2))), 104, n['coat'], sg * 30, CREAM, s=s, rot=(sg * 5 if rot is None else rot) + 3 * sin(t * 3 + i), flip=sg, c=n['skin'], pose=pose, open_=op[i], look=look or (-sg * .8, -.6), mood=mood, seed=i)


def truth(c):
    S, done = two(c, ROSE, dict(look=(-.3, .9), wide=.6, lid=.05, mood=-.3), dict(look=(.3, .9), wide=.6, lid=.05, mood=-.3), 860, .92); hands4(S.figs, c.T, 1360, hin(c.t, 0, .3)); return done()


def ask(c):
    S, done = two(c, NIGHT, dict(look=(-.2, .8)), dict(look=(.2, .8)), 860, .92); hands4(S.figs, c.T, 1360, look=(0, -1)); far_notes(S.front, c.T, 3, .6); return done()


def point(c):
    """Four hands, one answer: the way the song comes from."""
    q = hin(c.t, 0, .22); lk = ease(ramp(c.t, .1, .3)); S, done = two(c, TOMATO, dict(look=(.9 * lk, -.4 * lk), wide=.6), dict(look=(.9 * lk, -.4 * lk), wide=.6), 860, .92); hands4(S.figs, c.T, 1360, look=(.5, -.8), pose='point', rot=52 * q, op=(c.say('redhand'),) * 4, mood=.7)
    bubble(S.front, c.T, 'THAT WAY', 540, 1525, 112, (-110, -150), ramp(c.t, 0, .16)); far_notes(S.front, c.T, 4, .9, 1140, 420, 500, 480); return done(speed=.8)


def runner(p, t, x, y, s, n, lean, ph):
    """All of him, running to the right, pulled by his own hand."""
    with p.at(x, y - 26 * abs(sin(t * 9 + ph)), lean, s):
        for sg in (1, -1):
            a = sin(t * 9 + ph + (sg > 0) * pi); h = (sg * 26, 330); kn = (h[0] + 120 * a, 455 - 34 * max(0, a)); ft = (kn[0] - 60 + 90 * a, 580 - 70 * max(0, -a)); limb(p, [h, kn, ft], 62, '#2C2438'); limb(p, [ft, (ft[0] + 52, ft[1] - 4)], 42, INK, 2)
        arm(p, t, (-90, 130), (-215, 235 + 40 * sin(t * 9 + ph)), 58, n['coat'], 50, CREAM, s=.38, rot=215, flip=-1, c=n['skin'], pose='open', face=False)
        shape(p, [(-118, 90), (-60, 46), (60, 46), (118, 90), (106, 350), (-106, 350)], n['coat']); p.poly([(-34, 46), (6, 190), (40, 46)]).both(CREAM, INK, 7); p.soft([(-6, 62), (14, 62), (20, 150), (4, 186), (-12, 150)]).both(n['tie'], INK, 5)
        person(p, t, 10, -100, .92, n, (.8, -.1), .5, body=False, wide=.7, lid=.05, trip=1, beard=BEARD * .7, tilt=6)
        arm(p, t, (92, 130), (330, 40 + 12 * sin(t * 9 + ph)), 62, n['coat'], -24, CREAM, s=.62, rot=74, flip=1, c=n['skin'], pose='point', open_=.6, mood=.9, look=(.3, -.9), seed=4)


def run(c):
    """Their hands pull them. The song gets nearer with every step, and so does the door it comes through."""
    s = Shot(c.T, 0, 1.0); t = c.T; q = ease(c.u); p = s.place; z = lerp(.35, 1.25, c.u ** 1.6); x, y = lerp(960, 900, q), lerp(600, 640, q)
    with p.at(x, y, 0, z): crack(p, t, 0, 0, 1.)
    runner(s.figs, t, 300 + 60 * sin(c.t * 1.7), 930, .86, RED, 7, 0); runner(s.figs, t, 660 + 50 * sin(c.t * 1.4 + 1), 1080, .86, BLUE, 7, 2.0); far_notes(s.front, t, 5, lerp(.7, 1.5, q), x, y, -80, 520)
    return s.done(TOMATO, wide=lerp(90, 130, q), speed=.95)


def crack(p, t, x, y, k_):
    """A doorway of grey daylight: the funeral, seen from in here."""
    box(p, x - 150, y - 250, 300, 500, CREAM, 10, 12)
    with p: p.box(x - 124, y - 224, 248, 448).clip(); p.box(x - 124, y - 224, 248, 474).fill('#D8CFC0'); box(p, x - 104, y + 40, 208, 60, '#8C7462', 20, 7); person(p, t, x, y - 60, .34, dict(PRIEST, skin='#C4B5AA'), still=True, lid=.2); speaker(p, x + 80, y - 40, .28, t, 0)
    p.box(x - 124, y - 224, 248, 448).line(INK, 8)


def peek(c):
    """They have found it: from in here, a grey window on the real room, and themselves in it, one sip later."""
    s = Shot(c.T, 0, 1.0 + .05 * c.u); t = c.T; r = Shot(t, 0, 1.0); chapel(r.place, t, c.say('priest')); pair(r.front, t, r=dict(lid=.5, look=(0, .7)), b=dict(lid=.5, look=(0, .7)), still=True); [sipcup(r.front, t, sg, 0, .8, .98, skin=n['skin']) for sg, n in ((-1, RED), (1, BLUE))]
    room = grey(r.done(MUST, breathe=0)); z = .66; room = cv2.warpAffine(room, np.float32([[z, 0, 540 - 540 * z], [0, z, 770 - 880 * z]]), (W, H), flags=cv2.INTER_AREA); m = Pen(); m.oval(540, 770, 372, 470).fill('#FFFFFF'); f = s.figs; f.oval(540, 770, 392, 490).fill(INK)
    img = s.done(NIGHT, wide=100, speed=.8); a = cv2.GaussianBlur(m.raw()[..., 0].astype('f4') / 255, (0, 0), 1)[..., None]; img = img * (1 - a) + room * a; q = Pen(); q.oval(540, 770, 372, 470).line(INK, 12); q.oval(540, 770, 386, 484).line(CREAM, 16); q.oval(540, 770, 396, 494).line(INK, 8)
    for sg, n in ((-1, RED), (1, BLUE)): person(q, t, 540 + sg * 225, 1430, .70, n, look=(-sg * .3, -1), wide=.9, lid=.03, trip=1, beard=BEARD, seed=sg)
    return k.over(img, q.layer())


# ---- the two doors ---------------------------------------------------------------------------------------------------
def sign(p, x, y, l, words, col, size=88, turn=0.):
    w = k.width(words, WORDS, size) + 200; h = 150
    with p.at(x, y, turn): box(p, -w / 2, -h / 2, w, h, CREAM, 40, 10); oval(p, -w / 2 + 40, 0, 92, 92, col, 11); p.text(l, -w / 2 + 40, 48, 136, FAT, CREAM); p.text(words, 66, size * .35, size, WORDS, INK)


def doorA(c):
    """In here, a desk and a page with nothing on it."""
    S = Shot(c.T, 0, 1.0 + .06 * c.u); t = c.T; f = S.figs; person(f, t, 330, 940, .92, BLUE, **dict(IN, open_=c.say('blue'), look=(.6, .6))); person(f, t, 790, 930, .88, RED, **dict(IN, look=(-.6, .8), mood=-.4)); box(f, -60, 1190, 1200, 120, '#B5652B', 20, 11); box(f, 20, 1310, 110, 700, '#8A4A22', 0); box(f, 950, 1310, 110, 700, '#8A4A22', 0)
    with f.at(545, 1215, -3, .92): shape(f, [(-230, 90), (-180, -120), (180, -120), (230, 90)], '#FFFDF2', 10, False); f.text('SPEECH', 0, -56, 58, WORDS, INK); [f.poly([(-150 - 12 * i, -16 + 34 * i), (150 + 12 * i, -16 + 34 * i)], False).line('#93CEDC', 6) for i in range(3)]
    with f.at(745, 1190, 24 + 6 * sin(t * 5)): limb(f, [(0, 60), (0, -110)], 20, '#F2C230', 7); shape(f, [(-14, 60), (14, 60), (0, 96)], CREAM, 6)
    sign(S.front, 570, 480, 'A', 'WRITE IT', '#17A29C', 88, 1.5 * sin(t * 2)); return S.done(TEAL)


def doorB(c):
    """Out there: a microphone, and everybody already looking."""
    S = Shot(c.T, 0, 1.0 + .06 * c.u); t = c.T; p = S.place; f = S.figs
    for i, (x, y, z) in enumerate(((120, 850, .62), (400, 820, .62), (680, 820, .62), (960, 850, .62), (250, 1110, .78), (830, 1110, .78))): person(f, t, x, y, z, MOURN[i], mood=-.3, look=(clamp((540 - x) / 420, -1, 1), .5), lid=.05, seed=i)
    limb(f, [(540, 2000), (540, 1210)], 24, '#4A4152'); 
    with f.at(540, 1150, 4 * sin(t * 2)): oval(f, 0, 0, 74, 88, '#8E8496', 11); [f.poly([(-66, -40 + 40 * i), (66, -40 + 40 * i)], False).line(INK, 6) for i in range(3)]; box(f, -46, 74, 92, 54, '#4A4152', 12)
    sign(S.front, 570, 480, 'B', 'WING IT', '#D9432F', 88, 1.5 * sin(t * 2)); return S.done(MUST)


def door(p, t, x, y, w, h, col, letter, words, open_=.2):
    """It stands on (x, y), its bottom middle, and says what it is for."""
    box(p, x - w / 2 - 22, y - h - 22, w + 44, h + 22, CREAM, 14); box(p, x - w / 2, y - h, w, h, '#FFE79A', 4); q = 1 - .82 * open_; d = 46 * open_ * h / 500
    shape(p, [(x - w / 2, y - h), (x - w / 2 + w * q, y - h - d), (x - w / 2 + w * q, y + d), (x - w / 2, y)], col, 9, False); e = x - w / 2 + w * q
    with p.at(x - w / 2 + w * q / 2, y - h * .60, 0, max(.1, q), 1): p.text(letter, 0, 0, h * .40, FAT, CREAM); [p.text(v, 0, 112 + 78 * i, 76, WORDS, CREAM) for i, v in enumerate(words.split('|'))]
    oval(p, e - 24 * q, y - h * .47, 11 * max(.4, q), 13, '#F2C230', 6)


def choice(c, r={}, b={}, arms=None):
    S = Shot(c.T, 0, 1.0 + .02 * c.u); t = c.T; f = S.figs
    for sx, l, ws, col in ((-1, 'A', 'WRITE|IT', '#17A29C'), (1, 'B', 'WING|IT', '#D9432F')): door(f, t, 540 + sx * 262, 985, 420, 565, col, l, ws, .10 + .05 * sin(t * 2 + sx))
    pair(f, t, 1250, .74, 180, dict(dict(IN, open_=c.say('red'), look=(-.5, -.4)), **r), dict(dict(IN, open_=c.say('blue'), look=(.5, -.4)), **b))
    if arms: arms(f, S.front, t)
    return S.done(NIGHT, wide=90)


def pick(c): return choice(c, dict(look=(.8, -.4)), dict(look=(0, 0), mood=.1))
def fine(c): return choice(c, dict(look=(0, 0), mood=.7, lid=.08), dict(look=(-.9, 0)))


def lying(c):
    q = hin(c.t, -.05, .25)

    def a(f, front, t): arm(f, t, (110, 1900), (120, lerp(2100, 1400, q)), 110, RED['coat'], -40, CREAM, s=.76, rot=-8, flip=-1, c=RED['skin'], pose='open', open_=c.say('redhand'), mood=.1, look=(.3, -.2), seed=3); bubble(front, t, 'HE IS LYING', 610, 1520, 104, (-420, -170), ramp(c.t, 0, .16) * (1 - ramp(c.t, c.d - .95, c.d - .85)), 800)
    img = choice(c, dict(look=(-1, .3), wide=.8, lid=.03, mood=-.5), dict(look=(-1, .1), lid=.1, mood=-.3), a); z = hin(c.t, c.d - .9, .2)
    if z > 0: p = Pen(); 
    if z > 0:
        with p.at(540, 1572, 0, z): title(p, 'the comments decide', 0, 0, 80, '#FFD84A', WORDS)
        img = k.over(img, p.layer())
    return img
