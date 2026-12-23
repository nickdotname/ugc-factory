"""What makes a sound in the picture, by shot: the same times the stagings use (no bpy here, so the sound can be made anywhere)."""
import math


def beats_in(plan, b, off=0.0, every=1):
    """The song's beats inside a shot (seconds)."""
    per = plan['per']; k = math.ceil((b['t0'] - off) / per - 1e-6); out = []
    while k * per + off < b['t1'] - .02:
        if k % every == 0: out.append(round(k * per + off, 4))
        k += 1
    return out


def shot(plan, name): return next(b for b in plan['beats'] if b['shot'] == name)


def said(plan, name, word, d=0.0):
    """When the narrator says a word in a shot (else the shot's start + d)."""
    i = [b['shot'] for b in plan['beats']].index(name); return next((w['t0'] for w in plan['words'] if w['b'] == i and word in w['w'].upper()), shot(plan, name)['t0'] + d)


def sounds(plan): return globals().get('sounds_' + plan['story'], lambda p: [])(plan)


def sounds_troy(plan):
    s = lambda n: shot(plan, n); out = []
    out += [('knock', t, .95) for t in beats_in(plan, s('knock'))]
    out += [('tick', t, .25) for t in beats_in(plan, s('belly'))]
    w = said(plan, 'wall', 'KNOCK', 1.8); out += [('crash', t, .8) for t in beats_in(plan, s('wall')) if t >= w - .1] + [('boom', w, .7)]
    m = s('midnight'); out += [('click', m['t1'] - .62, .9), ('creak', m['t1'] - .55, .6)]
    out += [('boom', plan['drop'], 1.0), ('crash', plan['drop'], .55), ('whoosh', plan['drop'] - .25, .5)]
    j = s('jump'); out += [('thud', t, .5) for t in beats_in(plan, j)[1:]]
    out += [('cheer', said(plan, 'song', 'ONE', .5) - .05, 1.0), ('cheer', s('party')['t0'], .6)]
    out += [('clang', said(plan, 'song', 'YELLS', .3), .4)]
    k = said(plan, 'morning', 'KNOCK', .9); out += [('knock', k, 1.0), ('knock', k + plan['per'] / 2, 1.0), ('boom', plan['dur'] - .55, .5)]
    return out
