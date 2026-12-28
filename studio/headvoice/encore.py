"""Day 3 of `headvoice`: grandma out of her casket, over the chapel, at the microphone and down the hill. Her whole figure, a basketball, the wreath as a
hoop on her own lid, the people in the pews from the front, the hill. A shot asks for a scene by name (`do='flight'`): scene(film, T, state) adds what
it draws to the state (behind, under, over: (depth, pen -> drawing)), and room.py lays it with the room's own light; `hill` is a whole picture."""
import cv2, numpy as np
from .art import *
from .room import GRAN, RED, BLUE, PRIEST, GX, GY, PRI, FIG, frame, big, bgr
from . import room as Q, sky as SKY

DRESS, SKIN, STOCK, SLIP = GRAN['coat'], GRAN['skin'], '#E9DDF2', '#EE6F9A'
JOY = dict(mood=1., lid=.10, brow=.9, cheek=1., pupil=.45)
STAND = (((-66, 640), (-72, 770), (-80, 905), -4), ((66, 640), (72, 770), (80, 905), 4))
mixp = lambda a, b, u: tuple(lerp(x, y, u) for x, y in zip(a, b))


def slipper(p, x, y, r, s=1.):
    with p.at(x, y, r, s): solid(p, [(-44, -26), (20, -30), (70, 6), (74, 30), (-48, 32), (-58, 4)], SLIP, 8, -6, -8, .3, .2); ball(p, 34, -16, 19, '#FFFDF2', 6)


def handmic(p, x, y, r, s=1.):
    with p.at(x, y, r, s):
        solid(p, [(-19, 150), (-25, 20), (25, 20), (19, 150)], '#3B3350', 8, -7, 0); ball(p, 0, -16, 41, '#A9A3C2', 8, 45)
        with p: p.oval(0, -16, 37, 41).clip(); [p.poly([(-50, -62 + 15 * i), (50, -52 + 15 * i)], False).line(INK, 3, .5) for i in range(7)]; [p.poly([(-46 + 15 * i, -70), (-50 + 15 * i, 40)], False).line(INK, 3, .5) for i in range(7)]
        p.box(-31, 20, 62, 13, 6).both('#E8B23A', INK, 5)


def bball(p, x, y, r, a=0.):
    ball(p, x, y, r, '#F0812E', 9)
    with p.at(x, y, a, r / 60):
        with p: p.oval(0, 0, 57).clip(); p.poly([(-70, 0), (70, 0)], False).line(INK, 6); p.poly([(0, -70), (0, 70)], False).line(INK, 6); p.oval(-74, 0, 50, 62).line(INK, 6); p.oval(74, 0, 50, 62).line(INK, 6)


def granny(p, T, x, y, s, a, say=(0., 1.), arms=(None, None), legs=STAND, rot=0., flare=0., mic=None, held=None, hat='elf', cut=None):
    """All of her, her face's middle at (x, y). arms: (elbow, hand, the hand's turn, how closed) left and right, or None. cut: nothing below this line of hers."""
    hh = GRAN['hh']; w = 8 * sin(T * 5)
    with p.at(x, y, rot, s):
        if cut is not None: p.poly([(-1400, -1400), (1400, -1400), (1400, cut), (-1400, cut)]); p.c.clip()
        for h, n, f, r in legs or (): limb(p, [h, n, f], 40, STOCK, 9); slipper(p, f[0], f[1] + 8, r)
        solid(p, [(-206, 330), (-186, 246), (-78, 178), (78, 178), (186, 246), (206, 330), (196, 480), (250 + flare + w, 690), (120, 722 + w), (0, 706), (-120, 722 - w), (-250 - flare + w, 690), (-196, 480)], DRESS, 10, -40, -8, .38, .08)
        for i, (u, v) in enumerate(((-120, 330), (30, 350), (126, 420), (-60, 440), (-150, 540), (40, 530), (160, 600), (-60, 640), (70, 660))): [p.oval(u + 11 * cos(q), v + 11 * sin(q), 8).fill('#C9A6E8') for q in np.linspace(0, 2 * pi, 6)[:-1]]; p.oval(u, v, 6).fill('#FFD84A')
        limb(p, [(0, hh * .72), (0, hh + 82)], 84, dark(SKIN, .30))
        for i in range(-6, 7): ball(p, 15.5 * i, hh + 96 - .95 * i * i, 10, '#FFF6DF', 5)
        player(p, T, 0, 0, 1., dict(GRAN, hat=hat), a, say, blink=False, body=False, hatsway=1.6)
        for sx, q in zip((-1, 1), arms):
            if not q: continue
            e, h, r, c = q
            if mic and sx == 1: handmic(p, h[0] - 88, h[1] - 170, mic, 1.)
            sleeve(p, (sx * 158, hh + 160), e, h, 74, DRESS, SKIN, .92, r, sx, curl=c)
            if held and sx == held[0]: held[1](p, h, r)


# ---- what she does with her hands while she raps: (left, right) on the beat ----------------------------------------------
MIC = ((285, 420), (168, 350), -22, .9)
WAVE = [((-312, 130), (-238, -120), 4, 0.), ((-300, 420), (-306, 350), -70, 0.), ((-330, 150), (-300, -60), -16, 0.), ((-270, 520), (-236, 446), -40, .3)]
def rapping(T, song, seq=(0, 1, 2, 1)):
    """Where her free hand is, and how she bobs: a new place on every beat."""
    b = (song - 54.12) * 1.5; i = int(np.floor(b)); u = back((b - i) / .42, 1.3); A, B = WAVE[seq[(i - 1) % len(seq)]], WAVE[seq[i % len(seq)]]; q = 1 - abs(2 * ((b % 1) - .5))
    return tuple(mixp(x, y, u) if isinstance(x, tuple) else lerp(x, y, u) for x, y in zip(A, B)), dict(dy=16 * (1 - ease((b % 1) / .8)), tilt=5 * sin(pi * b) , turn=.30 * sin(pi * b / 2), lx=.3 * sin(pi * b / 2)), b


# ---- things ----------------------------------------------------------------------------------------------------------
def lid(p, x, y, r, s=1.):
    """Her casket's lid, by itself, lying; r=90 stands it up."""
    wood = '#A4602F'
    with p.at(x, y, r, s): solid(p, [(-504, 60), (504, 60), (514, 26), (430, -58), (-430, -58), (-514, 26)], wood, 11, -14, -20, .30, .34, False); p.poly([(-430, -32), (430, -32)], False).line(k.mix(wood, '#FFFFFF', .35), 6, .7)


def bed(p, t, front):
    """The casket with its lid gone: first the lining, then (front) the near side, so that she can sit between the two."""
    x, y = 540, 1690
    if not front: solid(p, [(x - 470, y + 8), (x - 452, y - 52), (x + 452, y - 52), (x + 470, y + 8)], '#F4E3EE', 11, -8, -12, .22, 0, False); [p.poly([(x - 400 + 100 * i, y - 48), (x - 412 + 103 * i, y + 4)], False).line(INK, 5, .35) for i in range(9)]; return
    solid(p, [(x - 430, y + 230), (x + 430, y + 230), (x + 470, y + 900), (x - 470, y + 900)], '#5A2746', 10, -14, -8, .3, 0, False); [p.poly([(x - 400 + 100 * i, y + 250), (x - 420 + 105 * i, y + 900)], False).line(INK, 6, .45) for i in range(9)]
    solid(p, [(x - 470, y), (x + 470, y), (x + 500, y + 60), (x + 470, y + 250), (x - 470, y + 250), (x - 500, y + 60)], '#8A4B2C', 11, -14, -16, .34, .10, False)
    for i in (-1, 0, 1): box(p, x + 300 * i - 70, y + 96, 140, 26, '#E8B23A', 13, 7); ball(p, x + 300 * i - 70, y + 109, 17, '#F6CF72', 6); ball(p, x + 300 * i + 70, y + 109, 17, '#F6CF72', 6)


def wreath(p, x, y, r, part, flat=.44, t=0., wob=0.):
    """The funeral wreath, lying like a hoop. part 0: its far half, 1: its near half, so that a ball can go through."""
    A = [a for a in np.linspace(0, 2 * pi, 23)[:-1] if (sin(a) > -.05) == bool(part)]; A = sorted(A, key=sin)
    with p.at(x, y, wob):
        for a in A: X, Y = r * cos(a), r * flat * sin(a); limb(p, [(X, Y), (X + 34 * cos(a + .7), Y + 26 * sin(a + .7) + 8)], 20, '#4F8F56', 6); limb(p, [(X, Y), (X + 30 * cos(a - .9), Y - 24)], 18, '#5FA35A', 6)
        for i, a in enumerate(A): X, Y = r * cos(a), r * flat * sin(a); rose(p, X, Y, 27, ('#D9566A', '#FFF1D0', '#E98C6A', '#B9558E')[i % 4])


def burst(p, x, y, u, n=34, seed=5, far=560):
    """Petals and roses thrown out of (x, y), u 0..1."""
    r = k.rnd(seed)
    if not 0 < u < 1: return
    for i in range(n): a, v, q, z = r.uniform(0, 2 * pi), r.uniform(.35, 1.), r.rand(), r.uniform(.6, 1.2); d = far * v * (1 - (1 - u) ** 2.6); X, Y = x + d * cos(a), y + d * sin(a) * .8 + 420 * u * u; z *= clamp((1 - u) * 3); \
        p.at(X, Y, 360 * q + 420 * u * (q - .5), z, z * (.5 + .5 * abs(sin(9 * u + 7 * q)))).__enter__(); solid(p, [(0, -46), (30, -10), (18, 34), (0, 46), (-18, 34), (-30, -10)], ('#FFC2D2', '#D9566A', '#FFDB94', '#FFFDF2')[i % 4], 6); p.c.restore()


def stars(p, x, y, r, t):
    for i in range(5):
        a = t * 4.2 + i * 2 * pi / 5; X, Y, z = x + r * cos(a), y + r * .34 * sin(a), .8 + .25 * sin(a)
        with p.at(X, Y, 40 * sin(t * 3 + i), z): p.poly([((30 if j % 2 == 0 else 13) * sin(j * pi / 5), -(30 if j % 2 == 0 else 13) * cos(j * pi / 5)) for j in range(10)]).both('#FFD84A', INK, 6)


FOLK = [dict(who='m', hw=112, hh=126, skin='#E8B28C', hc='#D8D2DE', coat='#2E2740', shirt='#2E2740', nose='round', top='bald'), dict(who='m', hw=104, hh=136, skin='#F2C6A2', hc='#3A2A3E', coat='#372B4C', shirt='#372B4C', nose='hook', top='brim'),
        dict(who='m', hw=126, hh=130, skin='#B97A58', hc='#2B2030', coat='#2A2E48', shirt='#2A2E48', nose='round', top='bowler'), dict(who='m', hw=106, hh=132, skin='#8E5A44', hc='#241A2C', coat='#40304F', shirt='#40304F', nose='hook', top='bun'),
        dict(who='m', hw=110, hh=126, skin='#F6CDB2', hc='#C46A3C', coat='#33304A', shirt='#33304A', nose='round', top='bob'), dict(who='m', hw=112, hh=140, skin='#D9A07C', hc='#8D8798', coat='#2B2540', shirt='#2B2540', nose='hook', top='grey')]
def mourner(p, t, x, y, s, c, a, say, seed=0.):
    """Somebody in the pews, from the front."""
    hw, hh, hc, top = c['hw'], c['hh'], c['hc'], c['top']; T = a.get('turn', 0.); fx = T * hw * .3
    with p.at(x + a.get('dx', 0), y + a.get('dy', 0), a.get('tilt', 0) * .6, s):
        if top == 'bun': ball(p, -fx, -hh * 1.32, 52, hc, 8)
        if top in ('bob', 'brim'): solid(p, [(-hw * 1.22, hh * .62), (-hw * 1.24, -hh * .5), (0, -hh * 1.3), (hw * 1.24, -hh * .5), (hw * 1.22, hh * .62), (hw * .7, hh * .7), (-hw * .7, hh * .7)], hc, 9, -12, -10)
        player(p, t, 0, 0, 1., c, {**a, 'dx': 0, 'dy': 0, 'tilt': 0}, say, seed=seed)
        cap = [(-hw - 8, -hh * .12), (-hw * .98, -hh * .72), (0, -hh * 1.24), (hw * .98, -hh * .72), (hw + 8, -hh * .12), (hw * .74 + fx, -hh * .52), (fx, -hh * .66), (-hw * .74 + fx, -hh * .52)]
        if top in ('bun', 'bob', 'grey', 'brim'): solid(p, cap, hc, 8, -14, -8, .3, .1)
        if top == 'bald': [ball(p, sx * (hw + 4) - fx * .3, -hh * .10, 28, hc, 7, 46) for sx in (-1, 1)]; p.soft([(fx - 52, hh * .50), (fx - 18, hh * .36), (fx, hh * .42), (fx + 18, hh * .36), (fx + 52, hh * .50), (fx, hh * .54)]).both(hc, INK, 6)
        if top == 'brim': solid(p, [(-hw * 1.75, -hh * .52), (-hw * .8, -hh * .80), (hw * .8, -hh * .80), (hw * 1.75, -hh * .52), (0, -hh * .44)], '#241634', 9, -14, -8, .3, .1); solid(p, [(-hw * .74, -hh * .72), (-hw * .62, -hh * 1.28), (hw * .62, -hh * 1.28), (hw * .74, -hh * .72)], '#241634', 9, -14, -8, .3, .1); rose(p, hw * .5, -hh * .82, 34, '#B9558E')
        if top == 'bowler': solid(p, [(-hw * 1.02, -hh * .60), (-hw * .86, -hh * 1.22), (0, -hh * 1.46), (hw * .86, -hh * 1.22), (hw * 1.02, -hh * .60)], '#1F1A30', 9, -16, -8, .3, .12); solid(p, [(-hw * 1.42, -hh * .56), (0, -hh * .74), (hw * 1.42, -hh * .56), (0, -hh * .46)], '#1F1A30', 9, -10, -6, .3, .1)
        if a.get('hands'):
            for sx in (-1, 1): h = a['hands']; q = 10 * sin(t * 6 + seed * 3 + sx); sleeve(p, (sx * 190, hh + 260), (sx * 270, hh * .9), (sx * (238 + q), lerp(hh + 420, -hh * .7, h)), 84, c['coat'], c['skin'], .86, sx * (10 + q), sx)


SEATS = [(150, 905, .60, 5), (430, 868, .60, 3), (700, 880, .60, 1), (960, 900, .60, 0), (30, 1200, .80, 2), (330, 1240, .82, 0), (690, 1230, .82, 4), (1010, 1200, .80, 1)]
def crowd(p, t, face, say, hands=0., jump=None, only=None):
    """The pews seen from where the brothers stand. face, say: functions of (seat, x)."""
    for i, (x, y, s, w) in enumerate(SEATS):
        if only is not None and (i < 4) != only: continue
        c = dict(FOLK[w]); a = dict(face(i, x)); a['dy'] = a.get('dy', 0) + (jump(i) if jump else 0); a['hands'] = hands; mourner(p, t, x, y, s, c, a, say(i, x), seed=i * 1.7)
        if i in (3, 7): box(p, -300, (1128 if i == 3 else 1560), 1700, 90, '#7A4A36', 10, 9); p.box(-300, (1206 if i == 3 else 1638), 1700, 900 if i == 7 else 60).fill('#4A2C2C')


# ---- the scenes ------------------------------------------------------------------------------------------------------
def rise(F, T, st):
    """Out of the casket: the lid goes, she sits up and tells them; then she sees the comment, and has a ball."""
    a = F.at('L1-.06'); u = T - a; b = F.at('L1.end+.55'); q = T - b; up = back(ramp(u, 0, .34), 1.5); say = F.R.mouth('gran', T); st['box'] = False; mad = 1 - ease(ramp(T, F.at('L1.end'), F.at('L1.end+.35'))); got = back(ramp(q, .42, .80)); down = ease(ramp(q, .12, .36)) * (1 - ramp(q, .36, .60)); read = ease(ramp(q, -.40, -.2)) * (1 - ease(ramp(q, .10, .24)))
    face = dict(JOY, lid=.05 * mad + .1, knit=1. * mad, brow=lerp(.9, -.1, mad), mood=lerp(1., -.5, mad), pupil=.3, dy=26 * down, lx=-.3 * read + .9 * got * (1 - mad), ly=-.95 * read + .7 * down - .1 * got, tilt=6 * mad * sin(T * 19) * (say[0] > .1) - 5 * got, turn=.35 * got)
    thump = max([1 - (T - F.at(x)) / .16 for x in F.d['bounce'] if 0 <= T - F.at(x) < .16] + [0])
    L = ((-330, 260), (-372 + 8 * sin(T * 17), 40), -22, 0.) if mad > .5 else ((-300, 330), (-214, 372 + 60 * down), -70, .3); R = ((330, 260), (372 + 8 * sin(T * 15), 40), 22, 0.) if mad > .5 else ((300, 360), mixp((210, 460), (262, 170), got), 10 * got, 0.)
    def draw(p):
        bed(p, T, 0); y = 1690 + 640 * (1 - up) - 520 - 50 * thump
        with p: p.poly([(-900, -900), (2000, -900), (2000, 1700), (-900, 1700)]); p.c.clip(); granny(p, T, 540, y, .80, face, say, (L, R), None, held=(1, lambda p, h, r: bball(p, h[0] - 12, h[1] - 196 - 14 * abs(sin(T * 5)), 92, T * 300)) if got > .02 else None)
        bed(p, T, 1); v = ramp(u, 0, .55)
        if v < 1: lid(p, 540 + 760 * v, 1600 - 2700 * v + 700 * v * v, 74 * v); burst(p, 540, 1560, ramp(u, 0, 1.3), 30, 8, 760)
        else: burst(p, 540, 1560, ramp(u, 0, 1.3), 30, 8, 760)
    st['over'] = [(1.12, draw)]


HOOP = (842, 792)
def hoop(p, T, part, hit=9.):
    x, y = HOOP; w = 7 * math.exp(-hit * 3.4) * sin(hit * 24) if hit > 0 else 0
    if part == 0: 
        with p.at(x + 6, 640, w * .3): solid(p, [(-72, -262), (72, -262), (126, -150), (86, 262), (-86, 262), (-126, -150)], '#A4602F', 11, -12, -14, .30, .24, False); p.poly([(-54, -236), (54, -236), (100, -146), (66, 236), (-66, 236), (-100, -146)]).line(k.mix('#A4602F', '#FFFFFF', .35), 6, .7); p.box(-56, -20, 112, 96, 4).line('#FFF1D0', 11)
        limb(p, [(x + 4, 770), (x - 2, 800)], 20, '#E8B23A', 6)
    wreath(p, x - 14, y + abs(w) * 1.6, 112, part, .40, T, w)


def leap(F, T, st):
    """She goes: down on her knees in the casket, then up and out of the picture."""
    u = T - F.at('L3.end+.2'); st['box'] = False; c = ease(ramp(u, 0, .22)) * (1 - ramp(u, .24, .34)); v = ramp(u, .26, .62); a = dict(JOY, ly=-.8, knit=.5, brow=.3)
    def draw(p):
        bed(p, T, 0); Y = 1170 + 110 * c - 2100 * v * v - 200 * v
        with p: p.poly([(-900, -2900), (2000, -2900), (2000, 1700 if v < .25 else 2600), (-900, 1700 if v < .25 else 2600)]); p.c.clip(); granny(p, T, 540 + 160 * v, Y, .80, a, (.5 * (v > 0), 1.), (((-330, 420), (-390, 560), -120, 0.), ((330, 60), (270, -170), 8, 0.)), STAND, rot=10 * v, held=(1, lambda p, h, r: bball(p, h[0] + 12, h[1] - 176, 92, T * 300)))
        bed(p, T, 1); burst(p, 540, 1640, ramp(u, .26, 1.2), 18, 3, 620)
    st['over'] = [(1.12, draw)]


def pewfaces(F, T, st):
    """Her shadow goes over the pews and every head goes with it."""
    a = F.at('L3.end+.95'); u = clamp((T - a) / 1.0); st.update(box=False, nofig=True, noport=True, priest=False, noflow=True, pews=False); X = -260 + 1650 * u; o = ease(ramp(u, .1, .45))
    face = lambda i, x: dict(turn=clamp((X - x) / 420, -1, 1), lx=clamp((X - x) / 330, -1, 1), ly=-.85, brow=1.2, lid=0., pupil=.12, mood=-.1, knit=.3); say = lambda i, x: (o * (.75 + .2 * sin(i * 2.)), .62)
    st['over'] = [(1., lambda p: crowd(p, T, face, say, jump=lambda i: -26 * math.exp(-((X - SEATS[i][0]) / 190) ** 2)))]; st['shade'] = X


def flight(F, T, st):
    """Across the chapel with all the time in the world; at the top she looks at us."""
    a, h = F.at('L3.end+1.95'), F.at('L3.end+4.7'); u = (T - a) / (h - a); hit = T - h; s_ = ease(ramp(u, 0, .26)) * .50 + .14 * ramp(u, .16, .86) + .36 * ramp(u, .80, 1.) ** 1.7; X = lerp(-60, 642, s_); Y = 1010 - 470 * sin(pi * .5 * min(1, s_ * 1.75)) + 175 * max(0, s_ - .66) / .34; st.update(box=False, nofig=True, priest=False, gone=True)
    wk = ease(ramp(u, .44, .52)) * (1 - ease(ramp(u, .70, .78))); k_ = ease(ramp(hit, 0, .15)); hang = 5 * math.exp(-max(0, hit) * 2) * sin(hit * 9) if hit > 0 else 0; fall = ramp(hit, .75, 1.05)
    face = dict(JOY, turn=.75 * (1 - wk) * (1 - k_), lx=.9 * (1 - wk) * (1 - k_), ly=-.35 * (1 - wk) + .1, wink=wk, mood=1., brow=1. + .2 * wk, tilt=-6 + 12 * wk, knit=.4 * (1 - wk) * (1 - k_)); say = (.55 * (1 - wk) + .3 * k_, 1.1)
    arm = (mixp((250, -40), (322, 190), k_), mixp((214, -250), (268, 66), k_), lerp(6, 14, k_), .15 + .7 * k_); legs = (((-60, 660), (-170, 790), (-330, 800 + 20 * sin(T * 3)), 50), ((70, 660), (210, 750), (180, 910), -8)); legs = tuple(tuple(mixp(q, r, k_) if isinstance(q, tuple) else lerp(q, r, k_) for q, r in zip(A, B)) for A, B in zip(legs, (((-60, 650), (-80 - 60 * hang * .1, 780), (-90 - 90 * hang * .1, 900), 10), ((60, 650), (50 - 60 * hang * .1, 780), (40 - 90 * hang * .1, 900), 0))))
    pf = dict(turn=-.5 + .4 * k_, lx=-.9 + .9 * k_, ly=-.9, brow=1.2, lid=0., pupil=.1, mood=-.4)
    if hit > .28: pf = dict(turn=0., lx=.6 * sin(T * 6), ly=.5 * cos(T * 6), brow=.6, lid=.35, mood=.3, tilt=6 * sin(T * 5), dy=40 * math.exp(-(hit - .28) * 6))
    # the ball: out of her hand, down through the wreath, onto the priest, away
    z = hit - .14; w = z - .17; bx, by = (lerp(793, 832, ramp(hit, 0, .14)), lerp(462, 772, ramp(hit, 0, .14) ** 1.5)) if z < 0 else (838, 772 + 900 * z + 900 * z * z) if w < 0 else (838 - 480 * w, 951 - 640 * w + 1900 * w * w); own = lambda p: hit > 0 and bball(p, bx, by, 56, 40 + hit * 420)
    st['behind'] = [(FIG, lambda p: hoop(p, T, 0, hit)), (FIG, lambda p: player(p, T, 872, 1096, .66, PRIEST, pf, (.7 * (hit < .28) + .12, .6), seed=5))]
    def her(p):
        if hit <= 0:
            for i in range(6): q = (T * .5 + i * .31) % 1; p.poly([(X - 200 - 420 * q, Y + 20 + 78 * i), (X - 330 - 420 * q, Y + 32 + 78 * i)], False).line('#FFFFFF', 7, .45 * (1 - q))
        granny(p, T, X + 12 * hang * .3, Y + 26 * k_, .62, face, say, (mixp((-330, 200), (-300, 330), k_) and ((-330, 210), (-430, 110 + 12 * sin(T * 3)), -50, 0.), arm), legs, rot=lerp(14, 0, k_) + hang, flare=70 + 14 * sin(T * 4), held=(1, lambda p, h, r: bball(p, h[0] + 30, h[1] - 166, 96, 40 + T * 60)) if hit <= 0 else None)
    st['front'] = [(FIG, her), (FIG, lambda p: (z < .10 and own(p), hoop(p, T, 1, hit), z >= .10 and own(p), burst(p, HOOP[0] - 14, HOOP[1] + 20, ramp(hit, .10, 1.6), 24, 5, 640)))]
    if hit > 0: st['shake'] = 16 * math.exp(-hit * 5) * sin(hit * 60)


def words(F, T, st):
    """The priest, with petals on his head, does his job. She already has the microphone."""
    st.update(box=False, nomic=True); up = back(ramp(T, F.at('L4:words-.1'), F.at('L4:words+.25')), 1.2); face = dict(JOY, lx=.8 * (1 - ramp(T, F.at('L4.end-.2'), F.at('L4.end-.05'))), turn=.4 * (1 - ramp(T, F.at('L4.end-.2'), F.at('L4.end-.05'))), lid=.25, tilt=4)
    st['front'] = [(FIG, lambda p: granny(p, T, 540, 1040 + 900 * (1 - up), .84, face, (0., 1.), (WAVE[3], MIC), None, mic=-24)), (PRI, lambda p: petalhead(p, T))]


def petalhead(p, T):
    for i, (x, y, r) in enumerate(((902, 806, -30), (948, 790, 10), (992, 812, 48), (922, 862, 80))):
        with p.at(x, y, r, .62): solid(p, [(0, -46), (30, -10), (18, 34), (0, 46), (-18, 34), (-30, -10)], ('#FFC2D2', '#D9566A', '#FFDB94', '#FFFDF2')[i], 7)


def verse(F, T, st, seq=(0, 1, 2, 1), x=540, y=1035, s=.86, plate=0.):
    """She raps. The mouth is on the words of the verse."""
    st.update(box=False, nomic=True); hand_, a, b = rapping(T, F.sung(T), seq); say = F.rapmouth(T); face = dict(JOY, **a); held = None
    if plate:
        hand_ = ((-262, 560), (-352, 500 - 14 * abs(sin(pi * b))), -20, .5)
        def held(p, h, r):
            X, Y = h[0] - 14, h[1] - 92; p.oval(X, Y + 10, 190, 34).both('#C9C4DC', INK, 9); p.oval(X, Y + 4, 158, 22).fill('#ECE8F8')
            for i, (u, v) in enumerate(((-100, -14), (0, -10), (98, -14), (-50, -58), (52, -58), (0, -104))):
                solid(p, [(X + u - 54, Y + v + 12), (X + u, Y + v - 50), (X + u + 54, Y + v + 12)], '#FFF1D0', 8, -8, -6, .2, 0, False); p.poly([(X + u - 48, Y + v + 2), (X + u + 48, Y + v + 2)], False).line(('#7FBF6A', '#E98C6A')[i % 2], 9)
        held = (-1, held)
    st['front'] = [(FIG, lambda p: granny(p, T, x, y + a['dy'], s, {**face, 'dy': 0}, say, (hand_, MIC), None, mic=-24, held=held)), (PRI, lambda p: petalhead(p, T) if not st.get('noport') else None)]


def platter(F, T, st): verse(F, T, st, plate=1., x=575)


def ontop(F, T, st):
    """The main show: on her own casket, the pews with their hands up."""
    st.update(box=True, lift=0., hatout=0., knock=0., nomic=True, pews=False); hand_, a, b = rapping(T, F.sung(T), (0, 2, 0, 2)); say = F.rapmouth(T); q = 1 - ease((b % 1) / .8); st['knock'] = .10 * q; up = 26 * q
    st['under'] = [(1.12, lambda p: (p.poly([(500, -200), (580, -200), (900, 1640), (180, 1640)]).fill('#FFF3C0', .24), p.oval(540, 1620, 360, 60).fill('#FFF3C0', .3)))]
    def her(p): w = 34 * sin(pi * b); legs = (((-66, 640), (-110 - w, 760), (-120, 905), -4), ((66, 640), (110 - w, 760), (120, 905), 4)); granny(p, T, 540, 990 + a['dy'] - up, .62, {**JOY, **a, 'dy': 0}, say, (hand_, MIC), legs, mic=-24, flare=20 * q)
    def hands(p):
        for i, (x, h) in enumerate(((30, 1.), (170, .7), (910, .7), (1050, 1.))):
            for sx in (-1, 1): z = 26 * sin(pi * b + i); sleeve(p, (x + sx * 40, 2100), (x + sx * 66, 1900), (x + sx * 50 + z, 1830 - 150 * h - 30 * q), 62, ('#2E2740', '#372B4C', '#2A2E48')[i % 3], ('#E8B28C', '#B97A58', '#F2C6A2', '#8E5A44')[i % 4], .66, sx * 6 + z * .4, sx)
    st['over'] = [(1.12, her), (1.25, hands)]


def between(F, T, st):
    """An arm round each of them. They would rather not have heard that."""
    st.update(box=False, nomic=True); song = F.sung(T); _h, a, b = rapping(T, song); say = F.rapmouth(T); d = 10 * sin(pi * b)
    L = ((-262, 330), (-318 + d, 402), -118, .2); st['front'] = [(FIG, lambda p: granny(p, T, 540, 1010 + a['dy'], .86, {**JOY, **a, 'dy': 0}, say, (L, MIC), None, mic=-24))]


def surfing(F, T, st):
    """Down in the dumps, on everybody's hands."""
    st.update(box=False, nofig=True, noport=True, priest=False, noflow=True, pews=False); _h, a, b = rapping(T, F.sung(T)); say = F.rapmouth(T); q = 1 - ease((b % 1) / .8); X = 300 + 90 * (F.sung(T) - 66.)
    face = lambda i, x: dict(turn=clamp((540 - x) / 500, -.7, .7), ly=-.9, lx=clamp((540 - x) / 500, -1, 1), brow=.9, lid=.05, mood=1., cheek=.8, tilt=6 * sin(pi * b + i)); say_ = lambda i, x: (.55 + .3 * sin(pi * b + i), 1.1); j = lambda i: -30 * abs(sin(pi * b / 1. + (i % 2) * pi / 2))
    st['over'] = [(1., lambda p: crowd(p, T, face, say_, 1., j, True)), (1., lambda p: granny(p, T, X, 800 - 34 * q, .60, {**JOY, **a, 'dy': 0, 'turn': .2}, say, (WAVE[2], MIC), (((-60, 640), (-110, 770), (-60 + 40 * sin(pi * b), 880), 0), ((60, 640), (90, 760), (110 - 40 * sin(pi * b), 890), 0)), rot=-64, mic=-24)), (1., lambda p: crowd(p, T, face, say_, 1., j, False))]


FALL = (68.55, 69.31)                                                                    # her portrait leaves its nail on `so good`, and lands on `concussion`
def bonk(F, T, st):
    """That head so good. The portrait comes off the wall and finds the priest."""
    song = F.sung(T); verse(F, T, st, (0, 2, 0, 2)); a, h = FALL; u = clamp((song - a) / (h - a)); lo = song >= h
    if song < a: st['tremble'] = 5 * sin(T * 40) * ramp(song, a - .7, a); return
    st['noport'] = True; hit = song - h; X, Y = lerp(GX, 948, u), lerp(GY, 892, u) - 330 * u * (1 - u) * 2; q = math.exp(-max(0, hit) * 7)
    pf = dict(turn=0., lx=.7 * sin(T * 6), ly=.6 * cos(T * 6), lid=.3, brow=.7, mood=-.2, tilt=7 * sin(T * 4), knit=.2)
    if not lo: st['front'].insert(0, (PRI, lambda p: fallen(p, T, X, Y, 9 * sin(u * 9) + 30 * u * (1 - u) * 4, None)))
    else: st['priest'] = False; st['front'].insert(0, (PRI, lambda p: (fallen(p, T, 948, 892 + 34 * q * sin(hit * 30), 6 * q * sin(hit * 40) + 3 * sin(T * 4), pf), stars(p, 948, 700, 150, T))))
    st['front'] = [x for x in st['front'] if x[0] == PRI][:1] + [x for x in st['front'] if x[0] == FIG]
    if 0 < hit: st['shake'] = 9 * math.exp(-hit * 7) * sin(hit * 60)


def fallen(p, T, x, y, r, head, say=(.35, .6), t=None):
    """Her frame off the wall. head: how the priest looks who is now in it."""
    if head is not None: player(p, T, x, y + 4, .68, PRIEST, head, say, seed=5)
    with p.at(x, y, r):
        with p.at(-GX, -GY): frame(p, T, dict(), empty=True)
        if head is not None:
            with p: p.oval(0, 0, 141, 183); p.c.clip(); player(p, T, 0, 12, .74, PRIEST, {**head, 'tilt': 0}, say, seed=5)
            p.oval(0, 0, 146, 188).line(INK, 9)


def after(F, T, st):
    """What everybody else saw. Then her casket leaves without anybody."""
    st.update(nomic=True, noport=True, priest=False); a = F.at(F.d['roll']); u = T - a; st['roll'] = 5 * sin(u * 45) * (0 < u < .45) + (1500 * max(0, u - .4) ** 2.2 if u > .4 else 0); say = F.R.mouth('priest', T); g = u > 0
    pf = dict(mood=.9, lid=.42, brow=.8, tilt=-6, turn=-.3, lx=-.5, cheek=.8, sweat=1.) if not g else dict(mood=-.4, lid=0., brow=1.2, pupil=.1, turn=-.2, lx=clamp(-.6 + 2 * u), ly=.8)
    st['front'] = [(PRI, lambda p: fallen(p, T, 948, 892, 4, pf, (max(say[0], .5 * g), say[1]))), (FIG, lambda p: held_mic(p, T))]


def held_mic(p, T):
    """In the real room it is Red who has the microphone."""
    with p.at(345, 1150, 0, .88): handmic(p, 84, 206, -24, 1.); sleeve(p, (196, 440), (292, 500), (172, 376), 100, RED['coat'], RED['skin'], .92, -22, 1, curl=.9)


# ---- outside -----------------------------------------------------------------------------------------------------------
def flying(p, T, x, y, r, s, c, a, say, legs=True):
    """One of them behind the casket like a flag, both hands in front of him."""
    with p.at(x, y, r, s):
        w = 18 * sin(T * 11 + x)
        if legs:
            for sx in (-1, 1): limb(p, [(sx * 70, 560), (sx * 74 + w, 760), (sx * 62 - w, 960)], 74, dark(c['coat'], .2), 10); solid(p, [(sx * 62 - w - 50, 940), (sx * 62 - w + 50, 940), (sx * 62 - w + 46, 1040), (sx * 62 - w - 46, 1040)], '#2A1A24', 9, -6, -6)
        for sx in (-1, 1): sleeve(p, (sx * 150, 300), (sx * 250, 40), (sx * 84, -330), 92, c['coat'], c['skin'], .9, -sx * 8, sx, curl=.8)
        with p: p.poly([(-900, -900), (900, -900), (900, 640), (-900, 640)]); p.c.clip(); player(p, T, 0, 0, 1., c, a, say, 1., blink=False)


def bridal(p, T, s):
    """Somebody else's big day, at the bottom of the hill."""
    for x in (-250, 250): limb(p, [(x, 10), (x, -330)], 26, '#FFFDF2', 8)
    limb(p, [(-250, -330), (-150, -470), (0, -515), (150, -470), (250, -330)], 26, '#FFFDF2', 8)
    for i, a in enumerate(np.linspace(pi, 2 * pi, 11)): rose(p, 252 * cos(a), -330 + 186 * sin(a), 30, ('#FFC2D2', '#FFFDF2', '#E98C6A')[i % 3])
    box(p, -170, -650, 340, 92, CREAM, 18, 9); p.text('WEDDING', 0, -584, 62, WORDS, '#DE342C')
    for x, c, dr, hc in ((-82, '#F2C6A2', '#2A2E48', '#3A2A3E'), (82, '#B97A58', '#FFFDF2', '#241A2C')):
        y = -14 * abs(sin(T * 7 + x)); solid(p, [(x - 52, 0), (x - 44, -170 + y), (x + 44, -170 + y), (x + 52, 0)] if x < 0 else [(x - 96, 0), (x - 40, -170 + y), (x + 40, -170 + y), (x + 96, 0)], dr, 9, -8, -6)
        if x > 0: solid(p, [(x - 62, -90 + y), (x - 58, -250 + y), (x, -300 + y), (x + 58, -250 + y), (x + 62, -90 + y)], '#FFFDF2', 7, -8, -6, .12)
        ball(p, x, -222 + y, 50, c, 8); p.soft([(x - 50, -226 + y), (x - 40, -272 + y), (x, -284 + y), (x + 40, -272 + y), (x + 50, -226 + y), (x, -252 + y)]).both(hc, INK, 7); [p.oval(x - 20 + 30 * j - 8, -218 + y, 11, 13).both('#FFFDF2', INK, 4) for j in (0, 1)]; [p.oval(x - 20 + 30 * j - 11, -218 + y, 5).fill(INK) for j in (0, 1)]; p.oval(x - 5, -192 + y, 11, 14).both('#5E1230', INK, 5)


def hill(F, T, st):
    """Down the hill: she stands on it like on a wave, Red has the handle, Blue has Red, and at the bottom is somebody else's wedding."""
    u0 = T - st['since']; lev = F.levat(T); img = SKY.evening(T, lev); p = Pen(); g = T * 950; near = ease(ramp(u0, .3, 6.5))
    for j, (sp, yy, s) in enumerate(((60, 700, .5), (110, 860, .7))):
        for i in range(3): SKY.cloud(p, (i * 640 + 300 * j - sp * T) % 1920 - 380, yy, s, ('#F6B9B0', '#FFD9C2')[j], 0, i + 1)
    p.soft([(-200, 1240), (100, 1090), (420, 1190), (760, 1270), (1300, 1230), (1300, 2100), (-200, 2100)]).both('#83B56A', INK, 7)
    with p.at(90 - 60 * u0, 1120 - 26 * u0, 0, max(.4, .95 - .09 * u0)): box(p, -70, -90, 140, 110, '#F3E6CE', 6, 7); solid(p, [(-90, -86), (0, -160), (90, -86)], '#B0455C', 7); box(p, -26, -230, 52, 90, '#F3E6CE', 4, 7); solid(p, [(-36, -226), (0, -300), (36, -226)], '#B0455C', 7); p.box(-18, -40, 36, 60, 12).both('#6B4A3C', INK, 6)
    with p.at(540, 1330, 11):                                                               # the slope: x runs down it
        p.poly([(-1100, 0), (1100, 0), (1100, 1300), (-1100, 1300)]).both('#5E9C6B', INK, 10); p.poly([(-1100, 46), (1100, 46), (1100, 150), (-1100, 150)]).both('#E9C98A', INK, 7)
        for i in range(8): X = (i * 300 - g) % 2400 - 1200; p.box(X, 90, 150, 16, 8).fill('#FFF1D0', .9)
        for i in range(12): X = (i * 210 - g) % 2520 - 1260; Y = 210 + 130 * ((i * 5) % 4); [limb(p, [(X, Y), (X + d, Y - 40)], 9, '#83B56A', 4) for d in (-22, 0, 22)]
        for i in range(5): X = (i * 520 - g * 1.0) % 2600 - 1300; Y = 260 + 110 * (i % 3); rose(p, X, Y, 26, ('#D9566A', '#FFD84A', '#B9558E')[i % 3])
        with p.at(lerp(680, 415, near), 74 + 66 * near, -11, lerp(.24, .56, near)): bridal(p, T, 1)
        hop = 16 * abs(sin(T * 8.5)); tilt = 2.2 * sin(T * 8.5); X, Y = 100 + 24 * sin(T * 1.6), -78 - hop
        for i in range(6): q = (T * 2.4 + i * .37) % 1; p.poly([(X - 260 - 560 * q, -30 - 86 * i), (X - 480 - 560 * q, -30 - 86 * i)], False).line('#FFFFFF', 8, .5 * (1 - q))
        with p.at(X, Y, tilt, .77):
            pull = 8 * sin(T * 13)
            sc = (.75 * (.8 + .2 * abs(sin(T * 9))), 1.); sr = max(F.R.mouth('red', T), (.45, 1.)); flying(p, T, -690, -58 + pull, 84, .36, dict(BLUE, hat='none'), dict(mood=-.8, brow=1.3, knit=.8, lid=0., pupil=.05, sweat=1.), sc); flying(p, T, -366, -22 + pull * .5, 82, .36, RED, dict(mood=-.6, brow=1.2, knit=.7, lid=0., pupil=.1, sweat=1.), sr)
            for x in (-170, 170): ball(p, x, 84, 44, '#3B3350', 9); p.oval(x, 84, 17).both('#E8B23A', INK, 6); a = T * 22; p.poly([(x - 34 * cos(a), 84 - 34 * sin(a)), (x + 34 * cos(a), 84 + 34 * sin(a))], False).line('#8D86A6', 7)
            solid(p, [(-262, -50), (262, -50), (280, -14), (262, 66), (-262, 66), (-280, -14)], '#8A4B2C', 11, -10, -12, .34, .10, False); [box(p, i * 150 - 42, 4, 84, 18, '#E8B23A', 9, 6) for i in (-1, 0, 1)]; solid(p, [(-272, -50), (272, -50), (264, -84), (226, -112), (-226, -112), (-264, -84)], '#A4602F', 11, -10, -14, .30, .34, False)
            w = 10 * sin(T * 5); arms = (((-330, 230 + w), (-440, 120 - w), -62, 0.), ((330, 210 - w), (430, 70 + w), 50, .85)); legs = (((-66, 640), (-150, 730), (-150, 890), -4), ((66, 640), (170, 740), (190, 890), 4)); granny(p, T, 8, -552 - .3 * hop, .46, dict(JOY, lx=.9, turn=.6, ly=.35, tilt=4 * sin(T * 5)), (.75 + .2 * sin(T * 9), 1.1), arms, legs, rot=-7 + 3 * sin(T * 3), flare=40, mic=None, held=(1, lambda p, h, r: handmic(p, h[0] + 6, h[1] - 80, 20)))
    img = k.over(img, p.layer()); b = cv2.resize(np.clip(img - .80, 0, 1), (W // 8, H // 8), interpolation=cv2.INTER_AREA); return np.clip(img + big(cv2.GaussianBlur(b, (0, 0), 9)) * .7, 0, 1).astype('f4')


SCENES = dict(rise=rise, leap=leap, pewfaces=pewfaces, flight=flight, words=words, verse=verse, platter=platter, ontop=ontop, between=between, surfing=surfing, bonk=bonk, after=after)
