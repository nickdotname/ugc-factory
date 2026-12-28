"""The noises of the eardrum film up to the drop: air in a tunnel, skin that shakes, small feet, four clicks."""
import numpy as np
def lay(J, mix, N):
    W, D = J['words'], J['drop']; w = lambda i, s, n=0: [a for t, a, b in W[i] if t.lower().strip('.,?!') == s][n]; P = [p[0][1] for p in W]; t_ = N.t_; SR = N.SR
    def hum(d): t = t_(d); return (N.filt(N.noise(d), 60, 260) * .5 + np.sin(2 * np.pi * 73 * t) * .05) * np.minimum(1, t / .3) * np.minimum(1, (d - t) / .2)
    def wob(d, f, a): t = t_(d); return np.tanh(1.6 * np.sin(N.sweep(f * (1 + .06 * np.sin(2 * np.pi * 7.3 * t))))) * (.6 + .4 * np.sin(2 * np.pi * 7.3 * t)) * a * np.minimum(1, t / .08) * np.minimum(1, (d - t) / .06)
    def click(): t = t_(.09); return (np.sin(2 * np.pi * 2300 * t) + .7 * np.sin(2 * np.pi * 3420 * t) + .4 * np.sin(2 * np.pi * 1210 * t)) * np.exp(-t / .012) * .55 + N.filt(N.noise(.09), 2000, 9000) * np.exp(-t / .004) * .7
    def squelch(d=.12): t = t_(d); return N.filt(N.noise(d), 300, 1800) * np.sin(np.pi * t / d) ** 2 * .6
    mix.add(hum(D - .02 - .55), .55, .55); mix.add(N.whoosh(.75, 200, 1500), .10, .8); mix.add(squelch(.2), .60, .5); mix.add(N.whoosh(.6, 150, 700), P[1], .25); mix.add(N.pop(520, 1.8), w(1, 'centimetre') - .15, .45)
    th = w(1, 'paper'); mix.add(wob(.5, 95, .20), th, 1.)
    x = P[2] + .15
    while x < P[3] - .15: mix.add(N.filt(N.noise(.03), 1200, 7000) * np.exp(-t_(.03) / .006), x, .30, float(np.sin(x * 9)) * .5); x += .058
    d = w(3, 'and') - w(3, 'hits'); mix.add(wob(d, 110, .22), w(3, 'hits'), 1.); d = P[4] - w(3, 'and'); mix.add(wob(d, 98, .16), w(3, 'and'), 1.)
    for k in range(int(d * 7.3)): mix.add(N.filt(N.noise(.02), 1500, 6000) * np.exp(-t_(.02) / .004), w(3, 'and') + k / 7.3, .28)
    g = w(4, 'grabs'); mix.add(wob(g - P[4] + .12, 128, .34), P[4], 1.); mix.add(squelch(.16), g, 1.2); mix.add(N.thud(70, .2), g + .10, .6); mix.add(wob(.5, 128, .05), g + .12, 1.)
    n = J['clicks'][0] - .24 - .30 - P[5]; x = P[5] + .05; k = 0
    while x < P[5] + n: mix.add(squelch(.07), x, .7, .2 - .1 * k * .2); mix.add(N.thud(150, .06), x, .22); x += .15; k += 1
    mix.add(squelch(.22), J['clicks'][0] - .24, .9)
    for c in J['clicks']: mix.add(click(), c, 1.15, .05)
