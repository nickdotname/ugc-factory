#!/usr/bin/env python3
"""digital.petri.dish, style `evolution`, film `fin` (2026-12-24): "your hand used to be a fin."
One limb fills the phone and never stops changing, and its bones glow through the skin in four colours: one bone, two bones, small bones, fingers. A lobe
fin, Tiktaalik's fin doing push-ups, a foot with eight toes, five toes, a paw; on the song's drop the same bones are a bat's wing, a whale's flipper and a
horse's leg (cousins, and it says so); then a hand that holds on, and yours, in a glove, holding the phone this film starts on.

    python studio/evolution_video.py SONG_DIR SEED OUT.mp4 | SHEET.png --frames 0,200,-10        with CQ_KNOBS='{"film": "fin"}'; --part and --join too

How it morphs: a stage is not a drawing but a set of numbers (POSES: angles, lengths, thicknesses, curls), and a morph moves the numbers, so every bone
keeps its length and its neighbours on the way. The places are the first film's (shaders/evolution.glsl), out of focus; the limb is shaders/fin.glsl.
The hand is nobody's: a knitted glove and a sleeve, no skin (docs/brain/evolution.md)."""
import evolution_video as V
from evolution_video import *

M = 42; HU, RA, UL, WB, DG, PM, FK, MU, CL = 0, 1, 2, 3, 10, 42, 45, 47, 49            # upper arm, forearm (2), wrist (7), 8 digits of 4 | palm, body, muscle, claws
HUE = np.array([(1., .62, .10), (1., .27, .30), (.62, 1., .22), (.16, .78, 1.)]); WORDS = ['one bone', 'two bones', 'small bones', 'fingers']
LINE, LAST, COUSIN = 'your hand used\nto be a fin.', 'now it holds\nyour phone.', 'a cousin, not an ancestor'
# key, age in years, words under it, source (docs/brain/evolution.md says what was read)
STAGES = [('fin', 385e6, 'something like Eusthenopteron', 'Wikipedia, Eusthenopteron: about 385 million; the fin has a humerus, a radius and an ulna'),
          ('prop', 375e6, 'something like Tiktaalik', 'Wikipedia, Tiktaalik: about 375 million; wrist bones; could prop itself up in shallow water; never claimed to be a direct ancestor'),
          ('eight', 365e6, 'something like Acanthostega', 'Wikipedia, Acanthostega: about 365 million; eight digits, webbed, for paddling'),
          ('five', 318e6, 'something like Hylonomus', 'as in the first film: 330 to 300 million'),
          ('paw', 160e6, 'something like Juramaia', 'as in the first film: Luo et al. 2011'),
          ('bat', -1, 'a bat\u2019s wing', 'Wikipedia, Homology (biology) and Bat wing development'),
          ('whale', -1, 'a whale\u2019s flipper', 'Wikipedia, Homology (biology) and Flipper (anatomy): five digits in toothed whales, extra phalanges'),
          ('horse', -1, 'a horse\u2019s leg', 'Wikipedia, Limbs of the horse: the ulna fused to the radius, one toe, splint bones'),
          ('grip', 18e6, 'something like Ekembo', 'Wikipedia, Ekembo: 20 to 11.6 million, among the earliest apes'),
          ('hand', 0, 'you', '')]
STARTS = [0, 8, 12, 16, 20, 24, 28, 32, 36, 40]                       # the beat each one lands on; 24 is the song's lift
SAY = [(0, 6.6, LINE), (8, 10.7, 'good for\npush-ups.'), (12, 14.7, 'eight toes.'), (16, 18.7, 'then five.'), (24, 30.7, 'same bones,\nother jobs.'), (36, 38.7, 'good for\nholding on.'), (42.6, 99, LAST)]
#            place, grown, water, look-at y, half height, tilt, azimuth, ground per beat, shadow on it, blur
WORLD = dict(fin=(1, dict(sea=1), 9, 1.2, 2.6, .10, 40, .10, 0, 7), prop=(2, dict(reed=1), .02, .2, 2.4, .62, 150, .20, .55, 7), eight=(1, dict(sea=.5, reed=.6), 9, .5, 2.4, .55, 150, .25, .25, 7),
             five=(3, dict(fern=.8), -9, .2, 2.3, .72, 160, .35, .7, 7), paw=(4, dict(fern=.7), -9, .2, 2.2, .72, 170, .35, .7, 7), bat=(4, {}, -9, 4.6, 3.1, -.30, 24, .3, 0, 5),
             whale=(1, {}, 9, 3.2, 3.0, -.12, 60, .5, 0, 5), horse=(7, dict(grass=1, acacia=1), -9, 1.55, 2.6, .05, 40, .9, 0, 5), grip=(5, dict(branch=0), -9, 1.6, 2.3, .02, 60, 0, 0, 5), hand=(8, dict(room=1), -9, 1.35, 1.9, .06, 62, 0, 0, 8))
#           key light on the limb (camera space), its colour, sky, ground light
KEY = {0: ((-.4, .8, .6), (1.5, 1.6, 1.4), (.35, .45, .48), (.18, .22, .2)), 1: ((-.25, .85, .50), (1.55, 1.75, 1.55), (.20, .42, .48), (.10, .20, .20)), 2: ((-.65, .55, .55), (2.2, 1.65, 1.1), (.38, .44, .54), (.22, .17, .12)), 3: ((-.45, .70, .55), (1.9, 1.8, 1.2), (.28, .38, .26), (.13, .13, .07)),
       4: ((-.60, .65, .45), (.95, 1.25, 1.85), (.22, .32, .54), (.07, .10, .14)), 5: ((-.35, .80, .50), (2.0, 1.9, 1.25), (.36, .50, .30), (.17, .24, .09)), 7: ((-.75, .30, .55), (2.4, 1.45, .75), (.34, .28, .32), (.20, .12, .07)), 8: ((-.45, .65, .65), (1.75, 1.55, 1.25), (.62, .64, .68), (.34, .29, .25))}
rad = math.radians; d2 = lambda a: np.array([C(rad(a)), S(rad(a))])


# ------------------------------------------------------------------ a limb is these numbers
#        ang  off  lengths of the 4 bones        skeleton r, skin r, pieces, bend per joint, z at the 4 joints
def D(ang, off=0., L=(0, 0, 0, 0), sr=.012, r=.03, seg=1., bend=0., z=(0, 0, 0, 0), claw=0., cr=.012, cz=0.): return [ang, off, *L, sr, r, seg, bend, *z, claw, cr, cz]
NONE = D(0, 0, (.004,) * 4, 0., .012)
BASE = dict(S=(.6, -.4), a1=140., L1=.3, a2=135., L2=.3, a3=135., hr=.036, rr=.024, ur=.022, gap=.032, ulen=1., us=0., wb=.022, ww=.055, wl=.075, m=(.10, .085, .075, .055), fl=.8, palm=(.05, .55), pw=.6, fk=(.12, -.10, .30, .34), fing=1.,
            web=(.01, 0., 0.), wc=(.3, .3, .2), ray=0., vein=0., bend=(0., 135.), arm=(.3, .3, .2), hnd=(.3, .3, .2), cla=(.12, .10, .08), body=(.3, .3, .2), fur=(0., 0.), knit=(0., 0.), scale=0., spot=0., wet=.2, kk=.06, claws=0., br=(0., .30, .10, 0.), clawn=1., jt=np.zeros((8, 4, 3)), jw=0., hoof=0.)

def pose(dig, **k): p = {q: np.array(v, float) for q, v in {**BASE, **k}.items()}; p['dig'] = np.array((dig + [NONE] * 8)[:8], float); return p
def hit(b, w=.30): return pulse(b, w)

def fin(b):
    s = S(b * PI / 2 - .4); sw = 7 * s; z = .05 * C(b * PI / 2)
    dg = [D(34 - i * 17, .05 - .025 * i, (.062, .046, .002, .002), .014, .030, bend=0) for i in range(5)] + [D(0, 0, (.004,) * 4, 0, .02)] * 3
    return pose(dg, S=(.40, -.20), a1=146 + sw * .6, L1=.23, a2=141 + sw, L2=.165, a3=136 + sw * 1.5, hr=.050, rr=.028, ur=.034, gap=.044, wb=.024, ww=.060, wl=.085, m=(.135, .125, .115, .095), palm=(.080, .42), fk=(.22, -.13, .34, .36), fing=0., web=(.020, 1., -.62), wc=(.46, .40, .24), ray=1.,
                bend=(z * 2.2, 138), arm=(.24, .31, .24), hnd=(.28, .32, .23), body=(.20, .28, .24), scale=1., spot=.5, wet=.9, kk=.09)

def prop(b):
    up = hit(b, .5); a = 1 - up
    dg = [D(40 - i * 15, .062 - .024 * i, (.075, .055, .035, .002), .0165, .034) for i in range(6)] + [D(0, 0, (.004,) * 4, 0, .02)] * 2
    return pose(dg, S=(.43, -.19 + .05 * up), a1=150 - 20 * up, L1=.25, a2=128 + 16 * up, L2=.19, a3=140 - 4 * up, hr=.056, rr=.040, ur=.027, gap=.046, wb=.029, ww=.070, wl=.10, m=(.15, .125, .115, .10), palm=(.080, .5), fk=(.22, -.13, .34, .36), fing=.25, web=(.022, 1., -.55), wc=(.40, .33, .18), ray=.8,
                bend=(.10 * up, 138), arm=(.27, .29, .17), hnd=(.30, .30, .17), body=(.25, .28, .17), scale=.8, spot=.8, wet=.95, kk=.08)

def eight(b):
    st = S(b * PI / 2); sp = 1 + .07 * S(b * PI)
    L = [(.10, .075, .055, .0), (.12, .085, .06, .04), (.13, .09, .065, .05), (.135, .095, .07, .05), (.13, .095, .07, .05), (.12, .085, .06, .045), (.105, .075, .055, .03), (.085, .06, .045, .0)]
    q = [D((56 - 16 * i) * sp, .080 - .0225 * i, [x * 1.12 for x in L[i]], .0145, .026, z=(0, .01, .01, 0)) for i in range(8)]; dg = q[1:6] + [q[0], q[6], q[7]]
    return pose(dg, S=(.50, -.30), a1=150 + 7 * st, L1=.24, a2=139 + 9 * st, L2=.17, a3=131 + 13 * st, hr=.050, rr=.032, ur=.027, gap=.036, wb=.019, ww=.066, wl=.055, m=(.125, .10, .092, .082), palm=(.055, .6), fk=(.20, -.12, .34, .36), web=(.013, 1., 0.), wc=(.33, .37, .20), ray=0., vein=.35,
                bend=(.10 * C(b * PI / 2), 135), arm=(.20, .30, .19), hnd=(.25, .34, .20), body=(.18, .28, .18), scale=.15, spot=.8, wet=1., kk=.05)

def step(b, ang, amp):
    """A foot on the ground: planted for a beat and a half while the body goes on, then lifted and put down again on the beat."""
    f = (b / 2) % 1.; u = f / .72 if f < .72 else None; x = lerp(-1, 1, u) if u is not None else lerp(1, -1, ease((f - .72) / .28)); up = 0 if u is not None else S(PI * (f - .72) / .28); return ang + amp * x, up

def five(b):
    d, up = step(b, 0, 9); g = (1 - .25 * up)
    L = [(.105, .085, .0, .045), (.135, .085, .065, .05), (.155, .09, .07, .06), (.16, .095, .075, .065), (.13, .075, .06, .045)]; A = (58, 32, 9, -14, -42)
    dg = [D(A[i] * g, .060 - .030 * i, [x * 1.24 for x in L[i]], .0145, .027, z=(.0, .018, .012, -.005), claw=.05, cr=.0125, cz=-.012) for i in range(5)]
    return pose(dg, S=(.60, -.50), a1=146 + d, L1=.32, a2=131 + d * .4, L2=.27, a3=134 - d * .7, hr=.040, rr=.024, ur=.022, gap=.032, wb=.0185, ww=.060, wl=.075, m=(.115, .082, .080, .056), palm=(.043, .6), web=(.008, 0, 0), bend=(.16 * up, 135), arm=(.36, .29, .13), hnd=(.42, .34, .16), body=(.33, .27, .13), cla=(.10, .08, .06), claws=1., scale=1., spot=.6, wet=.4, kk=.035)

def paw(b):
    d, up = step(b, 0, 9); g = (1 - .3 * up)
    L = [(.085, .075, .0, .045), (.135, .075, .055, .035), (.155, .08, .06, .04), (.15, .08, .06, .038), (.115, .07, .05, .032)]; A = (52, 26, 7, -11, -33)
    dg = [D(A[i] * g, .060 - .030 * i, [x * 1.24 for x in L[i]], .0145, .033, z=(.01, .035, .025, -.005), claw=.055, cr=.011, cz=-.022) for i in range(5)]
    return pose(dg, S=(.60, -.52), a1=146 + d, L1=.33, a2=130 + d * .4, L2=.30, a3=134 - d * .7, hr=.038, rr=.023, ur=.021, gap=.029, wb=.0175, ww=.058, wl=.072, m=(.135, .100, .090, .058), palm=(.048, .75), bend=(.18 * up, 135), arm=(.30, .19, .12), hnd=(.42, .26, .20), body=(.28, .18, .115), cla=(.50, .40, .33), claws=1., fur=(.034, .013), wet=.15, kk=.045)

def bat(b):
    f = S(b * PI + .5); fo = .5 + .5 * f; op = 1 - .10 * (1 - fo)
    A = (-62, 26, -2, -36, -76); A = [(x + 8) * (op if i else 1) for i, x in enumerate(A)]; L = [(.055, .055, .0, .02), (.40, .10, .04, .02), (.42, .25, .18, .10), (.40, .22, .16, .06), (.38, .19, .14, .06)]
    dg = [D(100, .03, L[0], .0095, .017, claw=.04, cr=.008, cz=.01)] + [D(A[i], .024 - .016 * i, [x * .92 for x in L[i]], .0085, .0125, bend=(0, 2, -7, -7, -5)[i]) for i in range(1, 5)]
    return pose(dg, S=(.61, -.62), a1=122 + 5 * f, L1=.34, a2=101 + 7 * f, L2=.56, a3=150 + 5 * f, hr=.026, rr=.022, ur=.009, gap=.018, ulen=.62, wb=.0115, ww=.026, wl=.035, m=(.085, .050, .046, .026), palm=(.024, .8), fk=(.16, -.08, .22, .25), web=(.0065, 2., 0), wc=(.21, .115, .10), vein=1., bend=(.34 * f, 140), arm=(.23, .145, .115), hnd=(.20, .12, .10), body=(.22, .13, .09), cla=(.45, .38, .32), claws=1., wet=.12, kk=.026)

def whale(b):
    s = S(b * PI / 2 + .6); A = (20, 9, 1, -8, -18); L = [(.085, .07, .035, .02), (.15, .20, .17, .13), (.155, .19, .16, .10), (.145, .13, .10, .06), (.12, .075, .05, .03)]
    dg = [D(A[i], .064 - .032 * i, L[i], .0175 - .001 * abs(i - 2), .026, seg=(1, 3, 3, 2, 1)[i], bend=(-6, -5, -4, -4, -3)[i]) for i in range(5)]
    return pose(dg, S=(.62, -.52), a1=140 + 6 * s, L1=.24, a2=134 + 8 * s, L2=.25, a3=133 + 12 * s, hr=.058, rr=.044, ur=.036, gap=.046, wb=.025, ww=.070, wl=.085, m=(.14, .13, .12, .10), palm=(.07, .55), fk=(.26, -.12, .40, .42), web=(.062, 3., -.45), wc=(.13, .19, .25), bend=(.30 * C(b * PI / 2 + .6), 136), arm=(.14, .20, .26), hnd=(.13, .19, .25), body=(.13, .19, .25), spot=.12, wet=1., kk=.09)

def horse(b):
    f = (b / 1.) % 1.; l = S(PI * min(1, max(0, (f - .30) / .62))) ** 1.3                              # up and down again: the hoof is there on every beat
    dg = [D(12, .026, (.004,) * 4, 0, .02), D(1.5, .030, (.17, .002, .002, .002), .0085, .018), D(0, 0, (.335, .125, .062, .050), .0265, .039, bend=9, claw=.05, cr=.056, cz=0), D(-1.5, -.030, (.17, .002, .002, .002), .0085, .018), D(-12, -.026, (.004,) * 4, 0, .02)]
    return pose(dg, S=(.47, 1.10), a1=222 - 6 * l, L1=.34, a2=265 - 24 * l, L2=.42, a3=265 + 44 * l, hr=.050, rr=.040, ur=.016, gap=.022, ulen=.40, us=1., wb=.022, ww=.044, wl=.062, m=(.20, .150, .118, .062), palm=(.040, .9), fk=(.10, .16, .34, .36), bend=(0, 270), arm=(.27, .150, .080), hnd=(.13, .080, .055), body=(.27, .15, .08), cla=(.20, .165, .135), claws=1., clawn=2., hoof=1., fur=(.013, .013), wet=.2, kk=.04)

def grip(b):
    g = hit(b, .4); z0 = .0; L = [(.13, .105, .0, .05), (.215, .150, .035, -.095), (.225, .165, .035, -.105), (.215, .155, .035, -.10), (.195, .125, .03, -.085)]; A = (44, 9, 2.5, -4, -11)
    dg = [D(A[i], .055 - .029 * i, L[i], .0150, .033 if i else .036, z=((.03, .11, .11, .17) if i == 0 else (.0, .055, .225, .235)), bend=(-14 if i == 0 else 0), claw=.022, cr=.0155, cz=.006) for i in range(5)]
    return pose(dg, S=(.74, -.92 + .02 * g), a1=128 + 2 * g, L1=.42, a2=119 - 2 * g, L2=.50, a3=101 + 3 * g, hr=.042, rr=.027, ur=.024, gap=.034, wb=.021, ww=.056, wl=.07, m=(.14, .115, .110, .066), palm=(.058, .6), fk=(.16, -.2, .2, .2), bend=(0, 135), arm=(.13, .070, .040), hnd=(.200, .150, .125), body=(.12, .065, .04), cla=(.09, .07, .06), claws=1., clawn=3., fur=(.036, .002), wet=.15, kk=.035, br=(.078, .285, .125, 4.))

GLOVE, SLEEVE = (.10, .30, .34), HOOD
def hand(b):
    """Nobody's hand: a knitted glove and the first film's sleeve. It spreads its fingers on the beat, then closes round the phone."""
    h = smooth(41.9, 43.1, b); g = hit(b, .4) * (1 - h); w = S(b * PI / 2) * (1 - h); sp = 1 + .13 * g
    L = [(.15, .115, .0, .085), (.235, .150, .092, .068), (.245, .168, .108, .072), (.230, .155, .100, .070), (.205, .118, .074, .062)]; A = (50, 13, 1.5, -10, -24)
    a = [D(A[i] * sp + (4 * w if i == 0 else 0), .062 - .031 * i, L[i], .0165, .036 if i else .040, z=(0, .015, .02, .01), bend=(-10, 0, 0, 0, 2)[i]) for i in range(5)]
    pc = v3(-.055 + .010 * S(b * PI / 2), .10, 0); jt = np.zeros((8, 4, 3)); jt[0] = [(.250, -.155, .03), (.268, -.03, .075), (.264, -.02, .085), (.165, .085, .128)]                     # the thumb over one edge
    for k_, y in enumerate((.215, .110, .005, -.090)): jt[k_ + 1] = [(.085 - .012 * k_, y - .055, -.03), (-.120, y - .005, -.03), (-.318, y + .012, .035), (-.232, y + .018, .128)]        # four fingertips over the other
    jt[:5, :, :2] += pc[:2] - (-.055, .10); go = smooth(46.1, 47.1, b); jt[1:5, 2:, 0] -= .20 * go; jt[0, 1:, 0] += .22 * go;      # and they let go of the glass at the very end
    sx = -.17 * h
    return pose(a, S=(.74 + sx, -1.08 - .10 * h), a1=lerp(128, 124, h), L1=.42, a2=lerp(121, 116, h) + 2 * w, L2=.54, a3=lerp(104, 108, h) + 5 * w, hr=.044, rr=.028, ur=.025, gap=.036, wb=.0225, ww=.060, wl=.075, m=(.17, .155, .150, .105), palm=(.066, .6), fk=(.16, -.2, .2, .2), arm=SLEEVE, hnd=GLOVE, body=SLEEVE, knit=(.45, 1.), wet=0., kk=.030, jt=jt, jw=h)

POSES = dict(fin=fin, prop=prop, eight=eight, five=five, paw=paw, bat=bat, whale=whale, horse=horse, grip=grip, hand=hand)
LEAD = dict(S=0., a1=0., a2=.15, a3=.3, L1=.1, L2=.2, dig=.45, web=.35, wc=.3, ray=.2, claws=.5, cla=.4, hnd=.3, knit=.3, br=.35)
def mixed(p, q, u): return {k: lerp(p[k], q[k], ease(min(1., max(0., u * 1.45 - LEAD.get(k, .2))))) for k in p}


# ------------------------------------------------------------------ numbers to bones
def outline(kind, g):
    """The edge of the flat skin, always 96 points from the front of the shoulder round the tip to the back, so one can become the other."""
    J, W0, f, r, S0, E0 = (g[k] for k in ('J', 'W', 'f', 'r', 'S', 'E')); T = J[:, 4]; tip = lambda i, e=.03: T[i] + unit(T[i] - W0) * e
    if kind == 1:                                                        # a fan from the wrist: fin rays, or toes with skin between
        if g['eight'] > .5: o = [5, 0, 1, 2, 3, 4, 6, 7]; P = [E0 + r * .05, W0 + r * .07]; P += sum([[tip(i, -.004)] + ([lerp((T[i] + T[j]) / 2, W0, .34)] if j is not None else []) for i, j in zip(o, o[1:] + [None])], []); P += [W0 - r * .07, E0 - r * .05]
        else: P = [E0 + r * .10, W0 + r * .13] + [W0 + f * .03 + (f * C(x) + r * S(x)) * R * (1 + .02 * S(x * 14)) for x, R in zip(np.linspace(1.35, -1.75, 25), np.interp(np.linspace(0, 1, 25), [0, .16, .34, .62, .85, 1], [.25, .41, .50, .43, .31, .21]))] + [W0 - r * .13, E0 - r * .10]; P = list(smoothed(np.array(P), 2))
    elif kind == 2:                                                      # a wing: thumb side of the arm, along the second finger, scallops from tip to tip, back to the body
        c = lambda a, b_, k: [lerp(lerp(a, b_, t), k, .34 * S(PI * t)) for t in (.2, .4, .6, .8)]; bd = S0 + np.array([.02, -.24]); P = [S0 + r * .02 + (E0 - S0) * .1, lerp(E0, W0, .1) + r * .10, lerp(E0, W0, .6) + r * .07, W0 + r * .02, J[1, 1] + r * .004, tip(1, .003), *c(T[1], T[2], W0), tip(2, .003), *c(T[2], T[3], W0), tip(3, .003), *c(T[3], T[4], W0), tip(4, .003), *c(T[4], bd, E0), bd]
    elif kind == 3:                                                      # a flipper: one smooth blade round all of it
        P = [S0 + r * .10, E0 + r * .105, W0 + r * .115, J[0, 2] + r * .055, J[1, 1] + r * .055, J[1, 2] + r * .05, J[1, 3] + r * .045, tip(1, .035), J[2, 4] - r * .035, J[2, 3] - r * .07, J[3, 4] - r * .045, J[4, 3] - r * .05, W0 - r * .125, E0 - r * .12, S0 - r * .11]; P = list(smoothed(np.array(P)))
    else: a = np.linspace(2.6, -2.6, 24); P = [W0 + f * .05 + (f * C(x) + r * S(x)) * .012 for x in a]
    P = np.array(P); d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; t = np.linspace(0, d[-1], 96); return np.c_[np.interp(t, d, P[:, 0]), np.interp(t, d, P[:, 1])]

def smoothed(P, k=3):
    for _ in range(k): P = np.r_[P[:1], np.array([q for a, b in zip(P, P[1:]) for q in (a * .75 + b * .25, a * .25 + b * .75)]), P[-1:]]
    return P


class Limb:
    """Numbers in, 57 round bones of skin, 42 of skeleton and the outline of the web out."""
    def __init__(self, p, kinds):
        self.p = p; A = self.A = np.zeros((N, 3)); B = self.B = np.zeros((N, 3)); R = self.r = np.full((N, 2), .01); self.n = np.tile(v3(0, 0, 1), (N, 1)); self.f = np.ones(N); self.k = np.full(N, float(p['kk'])); self.col = np.zeros((N, 4)); self.m = np.zeros((N, 4)); sr = self.sr = np.zeros((M, 2)); self.seg = np.ones(M); SA, SB = np.zeros((M, 3)), np.zeros((M, 3)); self.SA, self.SB = SA, SB
        F = lambda k: float(p[k]); z3 = lambda q, z=0.: v3(q[0], q[1], z); S0 = p['S']; E0 = S0 + d2(F('a1')) * F('L1'); W0 = E0 + d2(F('a2')) * F('L2'); f = d2(F('a3')); r = np.array([f[1], -f[0]]); f2 = d2(F('a2')); r2 = np.array([f2[1], -f2[0]]); wl, ww, g = F('wl'), F('ww'), F('gap'); m = p['m']; fl = F('fl')
        def put(i, a, b, ra, rb=None, col=None, fur=0., kn=0., horn=0., f_=1., k=None): A[i], B[i] = a, b; R[i] = ra, ra if rb is None else rb; self.col[i] = [*col, fur]; self.m[i, :2] = kn, horn; self.f[i] = f_; self.k[i] = F('kk') if k is None else k
        def sk(i, a, b, ra, rb=None, seg=1.): SA[i], SB[i] = a, b; sr[i] = ra, ra if rb is None else rb; self.seg[i] = seg
        arm, hnd, cla = p['arm'], p['hnd'], p['cla']; fa, fh = p['fur']; ka, kh = p['knit']; ew = unit(E0 - S0)
        put(HU, z3(S0), z3(E0), m[0], m[1], arm, fa, ka, f_=fl + .1); sk(HU, z3(S0 + ew * .02), z3(E0 - ew * F('hr') * .9), F('hr'), F('hr') * .92)
        jt = F('hr') * .9; ra_, rb_ = z3(E0 + r2 * g * .75 + f2 * jt * .4), z3(W0 + r2 * g - f2 * .012); put(RA, ra_, rb_, m[2], m[3], arm, fa, ka, f_=fl); sk(RA, ra_, rb_, F('rr') * .9, F('rr'))
        ua, ub = E0 - r2 * g * .75 - f2 * jt * lerp(.3, .9, F('us')), W0 - r2 * g - f2 * .012; ub = lerp(ua, ub, F('ulen')); ub = ub + r2 * g * .8 * F('us'); put(UL, z3(ua), z3(ub), m[2] * .96, lerp(m[2], m[3], F('ulen')) * .96, arm, fa, ka, f_=fl); sk(UL, z3(ua), z3(ub), F('ur') * 1.05, F('ur') * lerp(.35, .9, F('ulen')))
        for j in range(7):                                               # three next to the arm, four next to the fingers
            q = W0 + (f * wl * .27 + r * ww * (.74 - .74 * j) if j < 3 else f * wl * .80 + r * ww * (.96 - .64 * (j - 3))); s_ = F('wb') * (1.08 if j < 3 else .95); d = r * s_ * .32; sk(WB + j, z3(q - d, .004 * (-1) ** j), z3(q + d, 0), s_); put(WB + j, z3(q - d), z3(q + d), max(.004, m[3] * .72), None, lerp(arm, hnd, .75), lerp(fa, fh, .7), lerp(ka, kh, .9), f_=fl)
        J = self.J = np.zeros((8, 5, 2)); W1 = W0 + f * wl
        for i, dg in enumerate(p['dig']):
            an, off, *L = dg[:6]; s_, r_, seg, bend = dg[6:10]; z = dg[10:14]; cl, cr, cz = dg[14:17]; q = W1 + r * off; J[i, 0] = q; zz = 0.
            jw = F('jw') * (i < 5)
            for j in range(4):
                u_ = d2(F('a3') - an - bend * j * -1. * -1.); q2 = q + u_ * L[j]; zj = lerp(z[j], p['jt'][i, j, 2], jw); q2 = lerp(q2, p['jt'][i, j, :2], jw); a, b = z3(q, zz), z3(q2, zj); gp = unit(b - a) * min(s_ * .55, .3 * np.linalg.norm(b - a)); t = 1 - .13 * j; put(DG + 4 * i + j, a, b, r_ * (1.06 - .07 * j), r_ * (1.0 - .07 * j), hnd, fh, kh, k=min(F('kk'), r_ * 1.3 + .004)); short = min(1., np.linalg.norm(b - a) / .022)
                sk(DG + 4 * i + j, a + gp, b - gp, s_ * t * short * 1.0, s_ * t * .90 * short, seg); q, zz = q2, zj; J[i, j + 1] = q2; last = (a, b, u_) if L[j] != 0 and np.linalg.norm(b - a) > .012 else (last if j else (a, b, u_))
            a, b, u_ = last; kind = F('clawn'); e = unit(b - a); cs = F('claws') * min(1., cl / .02); hoof = max(0., 1 - abs(kind - 2)) * min(1, cl / .04); nail = max(0., 1 - abs(kind - 3))
            c0, c1 = b + e * r_ * .35 + v3(0, 0, r_ * .25), b + e * (r_ * .45 + cl) + v3(0, 0, cz); r0, r1 = cr, cr * .25
            if hoof > 0: c0, c1, r0, r1 = lerp(c0, b - e * .062, hoof), lerp(c1, b + e * .040, hoof), lerp(r0, cr * .74, hoof), lerp(r1, cr * 1.20, hoof)
            if nail > 0: c0, c1, r0, r1 = lerp(c0, b - e * .002 + v3(0, 0, r_ * .62), nail), lerp(c1, b + e * r_ * .72 + v3(0, 0, r_ * .50), nail), lerp(r0, r_ * .52, nail), lerp(r1, r_ * .46, nail)
            put(CL + i, lerp(b, c0, cs), lerp(b, c1, cs), max(r0 * cs, .002), max(r1 * cs, .0015), lerp(hnd, cla, min(1, cs * 1.6)), fh * (1 - cs), kh, cs, k=lerp(F('kk') * .5, .008, cs))
        pr, pf = p['palm']; kn = J[1:5, 1].mean(0) if np.linalg.norm(J[1:5, 1] - W1, axis=1).max() > .03 else W1; kn = W1 + (kn - W1) * F('pw')
        for j, x in enumerate((.62, 0., -.62)): put(PM + j, z3(W1 + r * ww * x - f * .02), z3(kn + r * ww * x * 1.15), pr, pr * .92, hnd, fh, kh, f_=pf)
        dx, dy, r0, r1 = p['fk']; put(FK, z3(S0 + (dx, dy), -.12), z3(S0 + (dx + .25, dy - .30), -.14), r0, r1, p['body'], fa, ka, f_=.8, k=.12); put(FK + 1, z3(S0 + (dx + .05, dy + .02), -.12), z3(S0 + (dx + .35, dy + .22), -.15), r0 * .9, r1, p['body'], fa, ka, f_=.8, k=.12)
        put(MU, z3(lerp(S0, E0, .12)), z3(lerp(S0, E0, .65)), m[0] * 1.04, m[1] * 1.08, arm, fa, ka, f_=fl + .1); put(MU + 1, z3(lerp(E0, W0, .10)), z3(lerp(E0, W0, .52)), m[2] * 1.12, lerp(m[2], m[3], .5) * 1.08, arm, fa, ka, f_=fl)
        BA = B - A; BA[np.linalg.norm(BA, axis=1) < 1e-4] += 1e-3; self.W0 = W0
        fg = F('fing'); hue = np.zeros((M, 3)); hue[HU] = HUE[0]; hue[RA:UL + 1] = HUE[1]; hue[WB:DG] = HUE[2]; hue[DG:] = lerp(HUE[2], HUE[3], fg); self.hue = hue
        so = d2(F('a3') + 5); self.hoof = (*so, float(np.dot(J[2, 4], so)) + .022, float(p['hoof'] > .6)); self.at = [lerp(S0, E0, .5), lerp(E0, W0, .5 + .38 * float(p["knit"][1])), W0 + f * wl * .5, np.mean([J[1, 3]], 0)]
        g_ = dict(J=J, W=W0, f=f, r=r, S=S0, E=E0); (k0, e0), (k1, e1), u = kinds; P = outline(k0, {**g_, 'eight': e0}); P = P if u >= 1 and k0 == k1 else lerp(P, outline(k1, {**g_, 'eight': e1}), u); self.poly = P; self.on = k0 > 0 or k1 > 0
        X = 768; im = np.zeros((X, X), np.uint8); q = ((P * .4 + .5) * X * 16).round().astype(np.int32); cv2.fillPoly(im, [q.reshape(-1, 1, 2)], 255, cv2.LINE_AA, 4); big = im > 127; d = cv2.distanceTransform((~big).astype(np.uint8), cv2.DIST_L2, 5) - cv2.distanceTransform(big.astype(np.uint8), cv2.DIST_L2, 5); self.map = cv2.GaussianBlur(d.astype(np.float32), (0, 0), 1.2) / (X * .4)


class Fin(V.Video):
    BARS = 12; DROP = 6; STAGES = STAGES

    def __init__(self, *a):
        self.kinds = [int(round(float(POSES[s[0]](0.)['web'][1]))) for s in STAGES]; super().__init__(*a); self.facts['stages'] = len(STAGES)
        if self.n > 24.2 * FPS: print('not rendered: 12 bars of this song are longer than 24 s'); sys.exit(3)

    def speeds(self): self.run = {}                                     # the ground is this film's own (uniforms)

    def stage(self, b):
        """Which stage it is and how far it has come: a morph takes the last beat and a bit before its bar line, and is there on it."""
        j = max([k for k, s in enumerate(STARTS) if b >= s - 1.25] or [0]); return j, 1. if j == 0 else min(1., (b - STARTS[j] + 1.25) / 1.35)

    def limb(self, i):
        b = self.beat(i); j, u = self.stage(b); q = POSES[STAGES[j][0]](b); q0 = max(0, j - 1); kinds = ((self.kinds[q0 if u < 1 else j], float(STAGES[q0 if u < 1 else j][0] == 'eight')), (self.kinds[j], float(STAGES[j][0] == 'eight')), ease(min(1, max(0, u * 1.45 - .35)))); p = q if u >= 1 else mixed(POSES[STAGES[q0][0]](b), q, u)
        if u < 1 and not self.kinds[q0]: p['web'][0] = q['web'][0] * max(.05, kinds[2])
        if u < 1 and not self.kinds[j]: p['web'][0] = lerp(p['web'][0], .003, kinds[2])
        L = Limb(p, kinds); L.phone = None; t = smooth(41.8, 43.0, b)
        if j == 9 and t > 0: L.phone = (v3(-.055 + .010 * S(b * PI / 2), lerp(-1.75, .10, t), lerp(.30, .078, smooth(.55, 1., t))), v3(1, 0, 0), v3(0, 1, 0), v3(0, 0, 1))
        return L, p, j, u, b

    PHONE = (.225, .40, .014)
    def camera(self, b, L):
        D0 = 5.; e = min(1., max(0., (b - 44.6) / 3.15)); az = .10 * S(b * .39 + .4) * (1 - ease(e * 1.6)); el = .06 * S(b * .27) * (1 - ease(e * 1.6)); lk = v3(0, 0, 0); D_ = D0; F = 1 / D0 / (1 + .022 * hit(b, .3) * (1 - ease(e * 2)))
        if e > 0: pc = L.phone[0]; end = self.PHONE[1] / F; D_ = math.exp(lerp(math.log(D0), math.log(end), ease(e))); k = ease(min(1, e * 1.15)); lk = pc * k + v3(0, 0, self.PHONE[2]) * k
        ro = lk + D_ * v3(S(az) * C(el), S(el), C(az) * C(el)); z = unit(lk - ro); x = unit(np.cross(z, v3(0, 1, 0))); return ro, x, np.cross(x, z), z, F, e

    def world(self, i, b, j, u):
        """The first film's places, seen by a camera of their own."""
        P, Q = (WORLD[STAGES[k][0]] for k in (max(0, j - 1), j)); e = ease(u); g = lambda k: lerp(P[k], Q[k], e); y, h, el, az = g(3), g(4), g(5), rad(g(6) + 2.5 * S(b * .3)); D_ = 7.6; look_ = v3(0, y, 0); ro = look_ + D_ * v3(C(el) * C(az), S(el), C(el) * S(az)); z = unit(look_ - ro)
        x = unit(np.cross(z, v3(0, 1, 0))); w0, w1 = P[2], Q[2]; wl = Q[2]
        if u < 1 and w0 != w1: hi, lo = 2.2, -.6; c = lambda w: min(max(w, lo), hi); wl = lerp(c(w0), c(w1), e) if max(w0, w1) > -3 else w1
        gr = [lerp(P[1].get(k, 0), Q[1].get(k, 0), smooth(0, 1, u)) for k in KINDS]; li = [lerp(np.array(a, float), np.array(c, float), e) for a, c in zip(LIGHT[P[0]], LIGHT[Q[0]])]; run = sum(0 if b < s else (min(b, s1) - s) * WORLD[STAGES[k][0]][7] for k, (s, s1) in enumerate(zip([-40] + STARTS[1:], STARTS[1:] + [99])))
        self.shade = g(8); self.blur = g(9); return dict(uRo=ro, uX=x, uY=np.cross(x, z), uZ=z, uF=h / D_, uBS=(0, -60, 0, .1), uA=np.tile([0, -60, 0, .01], (N, 1)), uB=np.tile([.01, 0, 0, .01], (N, 1)), uN=np.tile([0, 0, 1, 0], (N, 1)), uQ=np.tile([1e4, .01, 1, 0], (N, 1)), uSun=unit(li[0]), uSunC=li[1], uSky=li[2], uGnd=li[3], uFog=li[4], uFogD=float(li[5]), uWl=float(wl), uT=i / FPS, uScr=float(run), uGy=0.,
                    uKick=0., uW0=P[0], uW1=Q[0], uWipe=float(12 * u ** 1.6 + .01 if u < 1 else 99), uMix=float(u if u < 1 else 9.)), np.array(gr, 'f4')

    def scene(self, i):
        L, p, j, u, b = self.limb(i); ro, X, Y, Z, F, e = self.camera(b, L); U, gr = self.world(i, b, j, u); ss = float(os.environ.get('CQ_WORLD', .5)); w, h = int(W * ss) // 2 * 2, int(H * ss) // 2 * 2
        if self.W is None: self.W, self.C = GL('WORLD', w, h), GL('BODY', W, H, 'fin.glsl'); self.tex = self.C.ctx.texture((768, 768), 1, dtype='f4'); self.tex.repeat_x = self.tex.repeat_y = False
        g = self.W; g.set(**U); g.set(uR=(w, h)); g.p['uP'].write(gr[:g.p['uP'].array_length].tobytes()); g.fbo.use(); g.fbo.viewport = (0, 0, w, h); g.vao.render(5); bg = np.nan_to_num(g.read()[0][..., :3]); bg = cv2.GaussianBlur(bg, (0, 0), self.blur * ss); bg = cv2.resize(bg, (W, H), interpolation=cv2.INTER_CUBIC) * .80
        g = self.C; BA = L.B - L.A; BA[np.linalg.norm(BA, axis=1) < 1e-4] += 1e-4; w1 = 1 / L.f - 1; Bq = BA + L.n * (BA * L.n).sum(1)[:, None] * w1[:, None]; iq = 1 / (Bq ** 2).sum(1); k = np.maximum(L.k, .003); P0, P1 = (KEY[WORLD[STAGES[q][0]][0]] for q in (max(0, j - 1), j)); li = [lerp(np.array(a, float), np.array(c, float), ease(u)) for a, c in zip(P0, P1)]; kick = float(self.kick[i]) if 0 <= i < len(self.kick) else 0.
        ph = np.zeros((4, 4)); 
        if L.phone: pc, rt, up, nf = L.phone; ph = np.array([[*pc, 1.], [*rt, self.PHONE[0]], [*up, self.PHONE[1]], [*nf, self.PHONE[2]]])
        br, by, bz, ba = p['br']; ba = float(ba); q = d2(ba); c = v3(0, by, bz); half = 1.0; uBa = (*(c - v3(*q, 0) * half), br * .95); uBb = (*(v3(*q, 0) * 2 * half), br * 1.1); SBA = L.SB - L.SA; SBA[np.linalg.norm(SBA, axis=1) < 1e-4] += 1e-4; bw, ba_ = p['bend']; self.bw = (*p['S'], float(bw), rad(float(ba_)))
        g.set(uRo=ro, uX=X, uY=Y, uZ=Z, uF=F, uT=i / FPS, uA=np.c_[L.A, L.r[:, 0]], uB=np.c_[BA, L.r[:, 1]], uN=np.c_[L.n, w1], uQ=np.c_[iq, k, np.minimum(L.f, 1.) * .97, np.zeros(N)], uC=L.col, uM=L.m, uSa=np.c_[L.SA, L.sr[:, 0]], uSb=np.c_[SBA, L.sr[:, 1]], uSc=np.c_[L.hue, L.seg], uWp=(float(p['web'][0]), 1. if L.on else 0., float(p['web'][2]), 0.), uWc=p['wc'], uWr=(*L.W0, 0), uRay=float(p['ray']), uVein=float(p['vein']),
              uBend=self.bw, uHoof=L.hoof, uScale=float(p['scale']), uSpot=float(p['spot']), uWet=float(p['wet']), uGlow=.80 + .28 * kick, uSun=unit(li[0]), uSunC=li[1], uSky=li[2], uGnd=li[3], uPh=ph, uBa=uBa, uBb=uBb, uBS=(0, 0, 0, 2))
        self.tex.write(L.map.tobytes()); self.tex.use(3)
        if 'uWeb' in g.p: g.p['uWeb'].value = 3
        self.cam = (ro, np.stack([X, Y, Z]), H / 2 / F); U['uRo'], U['uX'], U['uY'], U['uZ'], U['uF'], U['uPh'] = ro, X, Y, Z, F, ph
        def flat(Q0, Q1, r): a, c = (self.project(q) for q in (Q0, Q1)); s = self.cam[2] / np.maximum(np.minimum((Q0 - ro) @ Z, (Q1 - ro) @ Z), .2); return a, c, r * s * 1.05
        fl = L.col[:, 3].max(); a, c, rr = flat(L.A, L.B, L.r.max(1) * np.maximum(L.f, 1) + L.col[:, 3] + k * .7 + .20); sa, sc, sr = flat(L.SA, L.SB, L.sr.max(1) + .055); sr[L.sr.max(1) < .0015] = -99; T = 60; pw = self.project(np.c_[L.poly, np.zeros(len(L.poly))]); pm = np.zeros((H // T, W // T), np.uint8)
        if L.on: big = np.zeros((H // 10, W // 10), np.uint8); cv2.fillPoly(big, [(pw / 10).round().astype(np.int32).reshape(-1, 1, 2)], 255); big = cv2.dilate(big, np.ones((9, 9), np.uint8)); pm = big.reshape(H // T, 6, W // T, 6).max((1, 3))
        near = lambda a, c, r, x, y, hr: np.flatnonzero(np.hypot(*(a + (c - a) * np.clip((((x, y) - a) * (c - a)).sum(1) / (((c - a) ** 2).sum(1) + 1e-6), 0, 1)[:, None] - (x, y)).T) < r + hr)
        sol = lambda x, y: False; bx = None
        if ph[0, 3] > .5: q = self.project(np.array([ph[0, :3] + ph[1, :3] * s * ph[1, 3] * 1.1 + ph[2, :3] * t * ph[2, 3] * 1.1 for s in (-1, 1) for t in (-1, 1)])); bx = (*(q.min(0) - 8), *(q.max(0) + 8))
        if br > .004: q0, q1, qr = flat(np.array([uBa[:3]]), np.array([np.array(uBa[:3]) + uBb[:3]]), np.array([br * 1.3 + .03]))
        g.fbo.use(); g.fbo.clear(); far_ = v3(0, 0, 0)
        for ty in range(0, H, T):
            for tx in range(0, W, T):
                cx, cy = tx + T / 2, ty + T / 2; n1 = near(a, c, rr, cx, cy, T * .7072); wb = L.on and pm[ty // T, tx // T] > 0; pp = bx is not None and bx[0] < tx + T and bx[2] > tx and bx[1] < ty + T and bx[3] > ty; bb = br > .004 and len(near(q0, q1, qr, cx, cy, T * .7072))
                if not (len(n1) or wb or pp or bb): continue
                l = np.zeros(N, np.int32); l[:len(n1)] = n1; n2 = near(sa, sc, sr, cx, cy, T * .7072) if len(n1) or wb else []; l2 = np.zeros(M, np.int32); l2[:len(n2)] = n2; vy = H - ty - T
                g.set(uL=l, uNL=len(n1), uK=l2, uNK=len(n2), uWp=(float(p['web'][0]), 1. if wb else 0., float(p['web'][2]), 0.), uPh=ph if pp else ph * np.array([[1, 1, 1, 0], [1] * 4, [1] * 4, [1] * 4]), uBa=uBa if bb else (0, 0, 0, 0)); g.fbo.viewport = (tx, vy, T, T); g.set(uRect=((tx - W / 2) / (H / 2), (vy - H / 2) / (H / 2), T / (H / 2), T / (H / 2))); g.vao.render(5)
        fg, fd = g.read(); al = fg[..., 3]
        if self.shade > .02:                                             # its shadow on the ground behind it
            s_ = cv2.GaussianBlur(cv2.resize(al, (W // 4, H // 4), interpolation=cv2.INTER_AREA), (0, 0), 7); s_ = cv2.warpAffine(s_, np.float32([[1, 0, 9], [0, 1, 15]]), (W // 4, H // 4)); bg = bg * (1 - self.shade * cv2.resize(s_, (W, H)))[..., None]
        img = bg * (1 - al[..., None]) + np.nan_to_num(fg[..., :3]); img = self.specks(img, i, b, j, u, e); self.at = [self.project(np.array([[*q, 0.]]))[0] for q in L.at]; self.grown = L
        img = np.maximum(img, 0) * .92; img = img * (2.51 * img + .03) / (img * (2.43 * img + .59) + .14); g_ = img @ np.array([.3, .59, .11], np.float32); img = g_[..., None] + (img - g_[..., None]) * 1.14; img = np.clip(img, 0, 1) ** (1 / 1.12); img = cv2.addWeighted(img, 1.12, cv2.GaussianBlur(img, (0, 0), 1.2), -.12, 0); g_ = cv2.GaussianBlur(cv2.resize(np.maximum(img - .66, 0), (W // 6, H // 6), interpolation=cv2.INTER_AREA), (0, 0), 7); img = img + cv2.resize(g_, (W, H)) * .75
        yy, xx = np.ogrid[-1:1:H * 1j, -.5625:.5625:W * 1j]; vg = np.sqrt(xx * xx + yy * yy); img = img * (1 - .34 * np.clip(vg - .55, 0, 1) ** 1.5 * 1.6)[..., None]; self.mask = fd[..., 1] * al if ph[0, 3] > .5 else None; self.U = U; self.st = (j, u, e); return np.clip(img, 0, 1)

    def project(self, P): ro, R, sc = self.cam; q = (P - ro) @ R.T; z = np.maximum(q[:, 2], .05); return np.c_[W / 2 + q[:, 0] / z * sc, H / 2 - q[:, 1] / z * sc]

    def specks(self, img, i, b, j, u, e):
        """Bubbles in the water, dust and fireflies elsewhere, all in the air between the limb and the lens."""
        if not hasattr(self, 'mo'): r = np.random.default_rng(self.seed); self.mo = r.uniform(0, 1, (90, 2)), r.uniform(0, 6.28, 90), r.uniform(.4, 1.3, 90)
        P, ph, sz = self.mo; wo = WORLD[STAGES[j][0]][0]; t = i / FPS; col = {1: (.26, .38, .36), 2: (.24, .19, .12), 3: (.26, .26, .12), 4: (.42, .55, .20), 5: (.26, .26, .14), 7: (.36, .24, .10), 8: (.18, .16, .12)}[wo]; o = np.zeros((H // 2, W // 2), np.float32); up = .10 if wo == 1 else .015
        for k in range(90):
            if (wo == 4 and k % 3) or (wo == 8 and k % 2): continue
            x = (P[k, 0] + .03 * S(t * .6 + ph[k])) * W / 2; y = ((P[k, 1] - up * sz[k] * t) % 1.) * H / 2; r = 1.0 + 1.6 * sz[k] + (9 if k % 11 == 0 else 0); a = .8 if r < 5 else .16; a *= .5 + .5 * S(t * 2.1 + ph[k]) if wo == 4 else 1.; cv2.circle(o, (int(x * 8), int(y * 8)), int(r * 8), a, -1, cv2.LINE_AA, 3)
        return img + cv2.resize(cv2.GaussianBlur(o, (0, 0), .8), (W, H))[..., None] * np.array(col, np.float32) * (1 - ease(e * 2))

    # ------------------------------------------------------------- the words
    def label(self, i):
        j, u = self.stage(self.beat(i)); q = max(0, j - 1); return (j, 1.) if u >= 1 or j == 0 else (q, 1 - u / .14) if u < .14 else (j, max(0., (u - .86) / .14))

    def words(self, img, i, al=1.):
        if al <= .01: return img
        b = self.beat(i); j, k = self.label(i); key, age, name, _ = STAGES[j]; lay = Image.new('L', (W, H)); d = ImageDraw.Draw(lay); T = lambda t, y, s, f=HEAD, k=1.: d.multiline_text((W / 2, y), t, font=fit(t, f, s, 940), fill=int(255 * al * max(0, min(1, k))), anchor='mm', align='center', spacing=4)
        for a, c, t in SAY:
            if a - .4 <= b < c or (a == 0 and b < c): T(t, 300, 100, k=min(1 if a == 0 else smooth(-.4, 0, b - a), 1 - smooth(c - .45, c, b)))
        if age < 0: T(name, 1316, 84, k=k); T(COUSIN, 1398, 52, k=k)
        else: a, c = self.years(age); T(a, 1296, 80, k=k); T(c or name, 1364 if c else 1376, 46 if c else 62, k=k); c and T(name, 1428, 50, k=k)
        T(V.NOTE, 1496, 38, k=1 - k if age < 0 else 1.); T(self.credit, 1552, 36, MONO, 1.)
        m = np.asarray(lay, np.float32) / 255; o = img.astype(np.float32)
        for y0, y1 in ((180, 430), (1220, 1610)):
            q = m[y0:y1]; s = np.clip(cv2.GaussianBlur(q, (0, 0), 14) * 1.7, 0, 1) * .66 + cv2.GaussianBlur(q, (0, 0), 3) * .65; r = o[y0:y1] * (1 - np.clip(s, 0, .88))[..., None]; o[y0:y1] = r * (1 - q[..., None]) + np.array([255, 253, 246], np.float32) * q[..., None]
        return self.tags(o, b, al).astype(np.uint8)

    TAGS = dict(fin=[(270, 1130), (300, 990), (185, 850), None], prop=[(270, 1130), (300, 990), (185, 850), None], hand=[None, (240, 1130), (230, 980), (190, 620)])
    def tags(self, o, b, al):
        """The names of the four kinds of bone, each in its colour, tied to its bone, while the first fin becomes the second."""
        j, u = self.stage(b); key = STAGES[j][0]; when = [(1, 10.7), (2, 10.7), (3, 10.7), (0, 0)] if j < 5 else [(0, 0), (40, 42.4), (40.4, 42.4), (40.8, 42.4)]
        for q, (a, c) in enumerate(when):
            k = min(smooth(-.15, .25, b - a), 1 - smooth(c - .4, c, b)) * al
            if k <= .01 or key not in self.TAGS: continue
            if not self.TAGS[key][q]: continue
            x, y = self.TAGS[key][q]; t = WORDS[q]; lay = Image.new('L', (W, H)); d = ImageDraw.Draw(lay); f = font(HEAD, 54); wd = f.getlength(t); px, py = self.at[q]; x0 = x + wd / 2 + 14; d.line([(x0, y), (lerp(x0, px, .97), lerp(y, py, .97))], fill=235, width=6); d.ellipse([px - 11, py - 11, px + 11, py + 11], fill=255); d.text((x, y), t, font=f, fill=255, anchor='mm'); m = np.asarray(lay, np.float32) / 255 * k; bb = np.clip(cv2.GaussianBlur(m, (0, 0), 9) * 1.8, 0, 1) * .7
            col = np.clip(HUE[q] * .75 + .30, 0, 1) * 255; o = o * (1 - bb[..., None]) * (1 - m[..., None]) + col.astype(np.float32) * m[..., None]
        return o
