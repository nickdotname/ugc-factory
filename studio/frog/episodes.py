"""THE FROG GAME (@retro.vibes.arcade), from 2026-12-27: a frog, a fly, and a game that loses a piece every level.

The rule: the fly always sits down on some part of the GAME ITSELF (a button, a number, the word LEVEL), the frog eats that instead, on the beat where
the song drops, and the next level has to be played without it. He wants one thing. Nobody speaks; two lines of words at a time; each level works for
somebody who has seen none of the others, and its last seconds are the first problem of the next one.

An episode: `song` and `from` (a downbeat) so that the drop falls on beat 40; `jumps` (from beat, to beat, beats he waits before he goes); `say` the words
(the pixel font reads a small "fl" or "fi" as an A: FLY in capitals); `fx` the game's own sounds (studio/sfx.py) under the untouched master.
THE SECRET (not before level 4): the fly only ever lands on buttons because it is the player's cursor. The frog has been chasing whoever is watching."""
E = {1: dict(song='myth-of-sisyphus', **{'from': 22.59}, beats=52.6, light='day', start='farm', seed=5, pop=32, fall=44, land=48,
             jumps=[(0, 6, 4), (6, 9, 1), (9, 12, 1), (12, 16, 1.2), (16, 20, 1.2), (20, 24, 1.2), (24, 28, 1.2), (28, 32, 1.2)],
             say=dict(want='all he wants<br>is that FLY', ate='he ate the<br>JUMP button', next="he can't stop<br>jumping"),
             fx=[('pop', 0, .5), ('pop', 2, .5)] + [('boing', q, .35) for q in (4, 7, 10)] + [('whoosh', q, .5) for q in (13.2, 17.2, 21.2, 25.2, 29.2)] + [('crack', 32, .9), ('click', 36.5, .7), ('hit', 40, .8), ('hic', 41.05, .9), ('boing', 41.5, .8), ('boing', 42.5, .8), ('boing', 43.25, .8), ('thud', 48, .9), ('boing', 48.5, .9), ('boing', 51.2, .9)]),
     2: dict(song='wont-be-the-same-again', **{'from': 7.06}, beats=60, light='dusk', start='garden', seed=5, pop=70, fall=71, land=72, jumps=[(0, 70, 1)],
             say=dict(want="he can't stop<br>JUMPING", ate='he ate<br>PAUSE', next='everything stopped.<br>except them', last='...and her'),
             fx=[('boing', q, .35) for q in (1, 2.4, 5.5, 11.5, 17.5, 23.5)] + [('crack', q, .8) for q in (3, 6, 12, 18, 24, 36, 36.5, 37, 37.5)] + [('thud', q, .5) for q in (4, 8, 14, 20, 28, 29, 30, 31)]
             + [('pop', 14.8, .6), ('boing', 35.6, .9), ('whoosh', 38, .5), ('click', 41.8, .7), ('hit', 44, .8), ('pop', 46, .5), ('pop', 48, .5), ('pop', 50, .5), ('pop', 52, .5), ('hic', 53.4, .7)])}
CAPTION = {1: "level 1. he just wanted the fly. now the game has no jump button\n\n\U0001f3a7 {name} \u2013 @close__quarters #retrogaming #lowpoly #indiegame #ps2",
           2: "level 2. he ate the jump button. now it goes off by itself\n\n\U0001f3a7 {name} \u2013 @close__quarters #retrogaming #lowpoly #indiegame #ps2"}
# What comes next (outlines; nothing here is built).
# Level 2 ends on her: he steps on the frozen bed, and the old lady who slept through everything opens her eyes. She is the first thing he wakes up.
NEXT = {
    3: dict(title='EVERYTHING STOPPED EXCEPT THEM', start='beach', want='the fly, at the top of a frozen world he can climb',
            tension="No jumps: he has to walk. Up a wave that stopped breaking, over gulls, a ball, a spilled drink, a man in the middle of a sneeze. Every step wakes that thing up for one beat, so he can never stand still, and what he has woken starts to come after him.",
            drop='The fly sits down on the height counter, on the 0. He eats the 0. The counter says " m". The game no longer knows where the ground is.',
            cliff='LEVEL 4: "there is no floor". The whole beach looks down, and goes.'),
    4: dict(title='THERE IS NO FLOOR', start='levels', want='the fly, falling beside him, not worried at all',
            tension="They fall through every level of the game, stacked: farm, market, snow, a boss who waves, then ones nobody finished (grey boxes, a sign that says TREE). He swims after the fly from one to the next, and there are fewer and fewer things in each.",
            drop='The last level is empty and white. The fly sits down on the word LEVEL. He is about to eat it, and stops: next to the fly there is an arrow, and it moves when the fly moves. The fly is the cursor.',
            cliff='LEVEL 5: he turns round, slowly, and looks at whoever is holding it. "he knows it is you".')}
