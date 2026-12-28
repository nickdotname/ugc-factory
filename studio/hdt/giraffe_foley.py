"""The noises of the giraffe film up to the song: clay, water, a heart, a paper night. Times from giraffe.json."""
import numpy as np
def lay(J, mix, N):
    W, D = J['words'], J['drop']; w = lambda i, s, n=0: [a for t, a, b in W[i] if t.lower().strip('.,?!') == s][n]; P = [p[0][1] for p in W]; t_, SR = N.t_, N.SR
    def squelch(d=.14, lo=250, hi=1700): t = t_(d); return N.filt(N.noise(d), lo, hi) * np.sin(np.pi * t / d) ** 2 * .7
    def stretch(d, a, b): t = t_(d); f = a * (b / a) ** (t / d); return np.tanh(1.8 * np.sin(N.sweep(f * (1 + .02 * np.sin(2 * np.pi * 22 * t))))) * np.sin(np.pi * t / d) ** .5 * .16 + N.filt(N.noise(d), 300, 1500) * np.sin(np.pi * t / d) * .25
    def heart(): y = np.zeros(int(.5 * SR)); a = N.thud(58, .2); b = N.thud(74, .16); y[:len(a)] += a; i = int(.17 * SR); y[i:i + len(b)] += b * .7; return y
    def plop(f=300): t = t_(.16); return np.sin(N.sweep(f * (1 + 2.2 * (t / .16) ** 2))) * np.exp(-t / .05) * .5
    mix.add(stretch(.7, 120, 420), .05, 1.); mix.add(N.pop(300, 1.6), .70, .5); d = .5; t = t_(d); mix.add(np.sin(N.sweep(520 * np.exp(-1.4 * t))) * .14 * np.sin(np.pi * t / d), w(0, 'runs'), 1.)
    x = w(0, 'heart') - .02; mix.add(squelch(.2), x - .28, .9)
    while x < P[1] - .2: mix.add(heart(), x, .9); x += .527
    for k in range(18): mix.add(N.drip(700 + 60 * (k * 7 % 9)), P[1] + .45 + k * .07, .30, .3 * np.sin(k * 5))
    mix.add(stretch(.5, 420, 200), w(1, 'so'), .9); mix.add(N.pop(500, 1.5), w(1, 'compression') - .1, .4)
    mix.add(N.whoosh(.8, 150, 900), P[2] + .05, .4); mix.add(squelch(.1), w(2, 'floor'), .4); mix.add(stretch(.28, 500, 180), w(2, 'so') + .12, .8); mix.add(N.thud(110, .2), w(2, 'so') + .42, .9); mix.add(plop(), w(2, 'so') + .48, 1.)
    mix.add(stretch(.8, 180, 560), P[3] + .1, .6)
    for j in range(3): mix.add(N.pop(640 - 90 * j, .7, .09), w(3, 'valves') - .12 + .10 * j, .7)
    mix.add(plop(180), w(3, 'park') + .1, .8); mix.add(plop(140), w(3, 'litre'), .7)
    for j in range(7): t = t_(.12); mix.add(np.sin(2 * np.pi * 523 * 2 ** ([0, 2, 4, 5, 7, 9, 11][j] / 12) * t) * np.exp(-t / .03) * .35 + N.filt(N.noise(.12), 1500, 6000) * np.exp(-t / .004) * .4, w(4, 'seven') + .085 * j, .8)
    mix.add(N.pop(260, 1.8), w(4, 'same') - .1, .5); a, b = w(5, 'by'), w(5, 'metres') + .1; t = t_(b - a); mix.add(np.sin(N.sweep(330 + 260 * np.abs(t / (b - a) - .45))) * .07 * np.sin(np.pi * t / (b - a)) ** .4, a, 1.)
    mix.add(stretch(.40, 160, 380), w(6, 'half') - .28, .9); mix.add(squelch(.2), w(6, 'half') + .1, 1.); mix.add(N.crunch(.16), w(6, 'purple') + .1, .7)
    d = w(7, 'so') - P[7]; t = t_(d); mix.add(N.filt(N.noise(d), 2500, 9000) * .10 * np.minimum(1, t / .3), P[7], 1.); n = 26
    for j in range(n): mix.add(N.pop(420 + 22 * (j * 11 % 17), 1.5, .05), w(7, 'so') + .03 + j * (P[8] - w(7, 'so') - .5) / n, .28, .4 * np.sin(j * 3))
    t = t_(P[9] - P[8]); mix.add(np.sin(2 * np.pi * 4300 * t) * (np.sin(2 * np.pi * 21 * t) > .2) * (np.sin(2 * np.pi * 1.6 * t) > 0) * .022, P[8], 1.); t = t_(.6); mix.add(N.filt(np.tanh(3 * np.sin(N.sweep(62 + 14 * np.sin(2 * np.pi * 27 * t)))) * .3 + N.noise(.6) * .2, 60, 700) * np.sin(np.pi * t / .6), P[8] + .02, .9)
    mix.add(N.whoosh(.42, 300, 2200), w(9, 'two') - .02, .7); mix.add(N.thud(80, .35), w(9, 'two') + .40, 1.1); mix.add(squelch(.16), w(9, 'two') + .41, .8)
    for j, x in enumerate(np.linspace(P[10] + .2, D - .35, 7)): mix.add(N.thud(170 + 20 * (j % 3), .06), x, .45); mix.add(stretch(.10, 300, 420), x + .04, .30)
