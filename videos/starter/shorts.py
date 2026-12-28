"""Shorts cut from this video. seg: pieces of scenes, from a to b seconds. Cut in silences, never inside a word.
lab: words on screen (from, to, lines, options); a time can be (piece, seconds into it). fr: the tall camera per shot, k is how much of the wide picture's width stays in view, cx and cy move it.
full: the long video's title in two lines, for the card at the end. song: (name, second to start). hush: pieces where the music steps aside.
quiet=1 on a piece leaves its captions out."""
from clock import S
s = S(1)
SHORTS = dict(
    octave=dict(
        seg=[dict(n=1, a=.2, b=s.w('Half') - .12), dict(n=1, a=s.w('Half') - .12, b=s.dur - .3)],
        lab=[(0, 3., ['Same string,', 'higher note?'], dict(y=330, sizes=[84, 84], cols=[(255, 250, 240, 255), (255, 214, 61, 255)]))],
        fr=dict(pluck=dict(k=.60, cx=-.05), twice=dict(k=.98, cy=-.05)), full=('Starter video', 'Replace this'), song=None))
