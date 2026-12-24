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
    out += [('thud', t + .08, .7) for t in beats_in(plan, s('wall')) if t < w - .3]
    m = s('midnight'); out += [('click', m['t1'] - .62, .9), ('creak', m['t1'] - .55, .6)]
    out += [('boom', plan['drop'], 1.0), ('crash', plan['drop'], .55), ('whoosh', plan['drop'] - .25, .5)]
    j = s('jump'); out += [('thud', t, .5) for t in beats_in(plan, j)[1:]]
    out += [('cheer', said(plan, 'song', 'ONE', .5) - .05, 1.0), ('cheer', s('party')['t0'], .6)]
    out += [('clang', said(plan, 'song', 'YELLS', .3), .4)]
    k = said(plan, 'morning', 'KNOCK', .9); out += [('knock', k, 1.0), ('knock', k + plan['per'] / 2, 1.0), ('boom', shot(plan, 'again')['t0'], .8), ('cheer', shot(plan, 'again')['t0'] + .05, .7), ('boom', shot(plan, 'gate')['hit'], .7), ('cheer', shot(plan, 'gate')['hit'], .6)]
    return out


def sounds_pyramid(plan):
    s = lambda n: shot(plan, n); out = [('thud', t, .45) for t in beats_in(plan, s('hook'))]
    b = s('stuck'); out += [('creak', b['t0'] + .1, .5), ('creak', b['t0'] + 1.1, .4)]
    d = plan['drop']; out += [('tick', d - plan['per'], .6), ('tick', d - plan['per'] / 2, .6), ('boom', d, 1.0), ('crash', d, .45), ('cheer', d + .05, .7)]
    out += [('thud', t, .5) for n in ('wet', 'rise') for t in beats_in(plan, s(n))] + [('clang', t, .35) for t in beats_in(plan, s('names'), every=2)]
    out += [('cheer', s('rise')['t0'], .7)]
    z = s('stop'); out += [('crack', z['t0'], .8), ('creak', z['t0'] + .5, .5), ('creak', z['t0'] + 1.6, .35)]
    out += [('ding', said(plan, 'today', 'TOP', .8), .5), ('boom', s('hook')['hit'], .7), ('cheer', s('hook')['hit'], .6), ('boom', s('again')['hit'], .8), ('cheer', s('again')['hit'], .6)]; return out


def sounds_pisa(plan):
    s = lambda n: shot(plan, n); per = plan['per']; d = plan['drop']; out = [('boom', s('hook')['hit'], .7), ('cheer', s('hook')['hit'], .6)]
    out += [q for n in ('floor1', 'floor2') for q in (('thud', s(n)['t0'] + .34, 1.0), ('cheer', s(n)['t0'] + .5, .5), ('ding', said(plan, n, 'STRAIGHT', 1.8), .45))]
    w, z = said(plan, 'floor3', 'PUSHES', 1.2), said(plan, 'floor3', 'SIDE', 2.2) - .05; out += [('creak', w, .6), ('creak', z, 1.0), ('boom', z + .05, .8), ('crash', min(z + .55, s('stop')['t0']), .35)]
    b = s('stop'); out += [('wind', b['t0'] + .2, .3), ('creak', b['t0'] + 1.3, .3)] + [('thud', t, .9) for t in beats_in(plan, s('crooked'))[:5]]
    b = s('bells'); out += [('ding', b['t0'] + .5 + .22 * i, .28) for i in range(3)] + [('creak', b['t1'] - .5, .5)]
    out += [('bell', d, 1.0), ('boom', d, .9), ('cheer', d + .05, .6)] + [('bell', t, .55) for t in beats_in(plan, s('ring'), every=2)[1:]]
    b = s('town'); out += [('creak', b['t0'] + .05, .8), ('cheer', b['t0'] + .1, .8)] + [('thud', t, .5) for t in beats_in(plan, b)[2:]]
    b = s('today'); out += [('chime', b['t0'] + .1, .25), ('click', said(plan, 'today', 'PHOTO', 1.6), .8)]
    b = s('nose'); out += [('pop', b['t0'] + .42 * (b['t1'] - b['t0']), .8), ('creak', b['t1'] - .28, .7)]
    h = s('again')['hit']; return out + [('creak', s('again')['t0'], .8), ('boom', h, .9), ('bell', h, .6), ('cheer', h, .8)]


def sounds_moon(plan):
    s = lambda n: shot(plan, n); per = plan['per']; d = plan['drop']; out = [('boom', s('hook')['hit'], .7), ('cheer', s('hook')['hit'], .6)]
    b = s('land'); w = said(plan, 'land', 'PRESS', 2.4); out += [('boom', b['t0'] + .62, .9), ('click', w + .02, 1.0)]
    b = s('silent'); out += [('blip', b['t0'] + 1.1, .10)]
    w = said(plan, 'boots', 'STEPS', .9); out += [('thud', w + .25, .9), ('chime', said(plan, 'boots', 'FEEL', 2.2), .4)] + [('thud', t, .35) for t in beats_in(plan, s('boots')) if t > w + .4]
    out += [('thud', t, .9) for t in beats_in(plan, s('jump'), every=4)] + [('tick', t, .55) for t in beats_in(plan, s('jump'))]
    b = s('earth'); out += [('static', b['t0'] + .1, .22), ('static', b['t0'] + 1.6, .16)]
    out += [('crack', d, 1.0), ('boom', d, 1.0), ('static', d, .5), ('crash', d + 2 * per, .5), ('cheer', d + 2 * per, .9)]
    out += [('boom', t, .45) for t in beats_in(plan, s('world'))[::2]] + [('cheer', s('world')['t0'] + .1, .7)]
    w = said(plan, 'prints', 'WAIT', 1.4); z = said(plan, 'prints', 'THOSE', 3.0); out += [('thud', w, .4)] + [('pop', z + .05 + .10 * i, .6) for i in range(3)]
    h = s('again')['hit']; return out + [('boom', h, .8), ('cheer', h, .8), ('boing', h + .12, .7)]
