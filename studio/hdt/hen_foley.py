"""The noises of the hen film up to the drop: beaks, corn, an egg, a loudspeaker going down. Times come from hen.json."""
import numpy as np
def lay(J, mix, N):
    W, D = J['say'], J['drop']; E0, C2, G = W['drops1'], W['eats2'], W['speaker'] + .12
    b = N.birds(D - .25); n = int(.3 * N.SR); b[-n:] *= np.linspace(1, 0, n); mix.add(b, 0, .8)
    for i, x in enumerate((0., .13, .27, .40, .52)): mix.add(N.crunch(), x, .95 if i % 2 else .7, .15); mix.add(N.beatbox(150), x, .22)
    for x in (.70, .84, .98): mix.add(N.crunch(.10), x, .30)
    mix.add(N.gulp(.3), .86, .5); mix.add(N.whoosh(), 1.0, .22, -.3); mix.add(N.cluck(470), E0 - .16, .8, .2); mix.add(N.pop(380, 2.6, .14), E0 - .01, 1., .1); mix.add(N.wicker(), E0 + .41, .9, -.2); mix.add(N.thud(140, .15), E0 + .41, .35, -.2)
    O = W['out']; mix.add(N.cluck(500), O - .16, .6, .2); mix.add(N.pop(420, 2.6, .14), O - .01, .8, .1); mix.add(N.wicker(), O + .41, .7, -.2)
    mix.add(N.cluck(560), W['but'] + .1, .5, .2); mix.add(N.whoosh(.5, 250, 1500), C2 - .42, .26, .3); mix.add(N.whoosh(.25, 300, 2600), G - .28, .45, .2); mix.add(N.crunch(.16), G, .8); mix.add(N.thud(80, .3), G, .8); mix.add(N.gulp(.62), G + .10, 1.1); mix.add(N.thud(62, .4), G + .66, .9); mix.add(N.cluck(300, .2), G + .82, .5)
    d = D - W['it2'] - .02; mix.add(N.rattle(d), W['it2'], 1.); mix.add(N.rumble(d), W['it2'], 1.); mix.add(N.strain(max(.2, W['beat'] - W['a2'] - .22)), W['a2'] + .22, 1.1)
