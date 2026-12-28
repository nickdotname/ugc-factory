"""Starter scene: a string, and the same string stopped halfway. Copy this folder and replace everything."""
from parts import *
from clock import S
s = S(1); W = s.w; d_ = s.d
A, B = V(-3.2, 1.5, 0), V(3.2, 1.5, 0)          # the two ends of the string


def string(m, t0, T, part=1., speed=3.):
    """the string, swinging since t0. Only `part` of it moves; the color is sound, so it is cyan"""
    x = np.linspace(0, 1, 90); k = math.exp(-1.1 * max(0, T - t0)) if T > t0 else 0.
    y = .30 * part * k * np.sin(np.pi * np.clip(x / part, 0, 1)) * math.sin((T - t0) * 2 * math.pi * speed / part)
    P = A + (B - A) * x[:, None]; P[:, 1] += y; line3(m, P, .035, CY if k > .02 else CRM)


def bridge(m):
    for p in (A, B): bx(m, p + V(0, -.42, 0), (.22, .90, .5), hexc('#8a4a30'), .03, layer=6)
    bx(m, (0, .55, 0), (7.2, .28, 1.1), hexc('#b9713a'), .04, layer=6)


def pluck(F, t, T, D):
    """the whole string"""
    w = F.world('teal'); m = Mesh(); d = Mesh(); bridge(m); string(d, W('string') + .1 if T < d_['open'] else d_['open'], T)
    P3(m, (-4.6, 0, -.6), .9, **SITK, fit='shirt', col='#d8402f', hair='short', smile=.5)
    bx(m, (-4.6, .28, -.7), (.5, .56, .5), hexc('#4a3040'), .03, layer=6); e = ss(0, D, t)
    return F.go(w, lerp((-1.6, 2.3, 7.4), (.2, 2.2, 6.6), e), lerp((-.8, 1.3, 0), (0, 1.35, 0), e), 42, [(m, True), (d, False)])


def finger(F, t, T, D):
    """a hand comes down on the middle"""
    w = F.world('teal'); m = Mesh(); d = Mesh(); bridge(m); u = float(eo((T - W('put') + .1) / .6)); string(d, W('pluck', 0) - .05, T, .5)
    bighand(m, lerp((0, 3.6, .5), (0, 1.92, .16), u), (0, -1, -.15), (0, -.1, -1), 4.2, 'c', .25, '#4f8f6a')
    e = ss(0, D, t); return F.go(w, lerp((1.6, 2.5, 5.6), (.6, 2.2, 4.6), e), (0, 1.5, 0), 40, [(m, True), (d, False)])


def twice(F, t, T, D):
    """the point, in solid letters"""
    w = void(F, (.05, .06, .15)); d = Mesh(); string(d, d_['octave'], T, .5); dust(d, 50, 3, T)
    eq(d, [('half the string', CY, W('Half')), ('=', Wt, W('twice') - .15), ('twice the speed', Yl, W('twice'))], .50, (0, 2.35, 0), T)
    e = ss(0, D, t); return F.go(w, lerp((-.5, 1.7, 8.2), (.4, 1.8, 7.4), e), (0, 1.75, 0), 42, [(d, False)])


SCENE = Scene(s, [(0, pluck), (W('Now') - .14, finger), (W('Half') - .14, twice)],
              lab=[(W('octave') - .1, s.dur - .5, 'octave', 'twice as many swings a second')])
