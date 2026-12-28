"""Sounds of the starter video. tools/mixer.py says what each function gives back."""
from sounds import *


def cues(n, s, X):
    return []          # [('talk', 1.351, 0., s.dur, 0, .5, .8)] once the songs are here


def demos(n, s, X, K):
    a, b = s.d['open'], s.d['octave']; note = lambda f: rv(pno(f, 1.8), SMALL, .25, .9)
    return [(a, note(110), .3), (b, note(220), .3)], [(a - .1, a + 1.7), (b - .1, b + 1.7)]


def small(n, s, X):
    return [(s.w('Now') - .25, whoosh(.45, 300, 1700, .15), .6), (s.w('down') + .1, thud(110, 30, .8), .3), (s.w('twice') - .02, blip(340, 730), .08, .3)]
