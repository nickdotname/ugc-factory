"""The town-law stories (style `townlaw`, what.if.town). How to write one, from the videos that carry (docs/brain/research/
what-if-town.md section 10):

1. "In this town, ..." and one rule, finished in under four seconds, that needs no second sentence. Show it while it is said.
2. Two people living with it, one joke each, somewhere else each time.
3. One kid it goes wrong for, through something he can't help (a hiccup, a yawn, a crush).
4. Every way of fixing it makes it worse, for more people each time.
5. The whole town pays. A place nobody would have guessed from line 1.
6. "Everybody except ...": the one the rule never touched, on screen from the first second.
7. The last sound is the first picture again.

A beat: (who, text, shots, extra). who: n the narrator (Red), red, blue, crowd. *word* = yellow. shots: [(action, share of the
beat, {data})], actions in animkit/skills/blox/law_actions.js. extra: say (what the voice reads, with [directions]), on (this beat
starts on the song's next beat), pause (seconds of quiet before it), hold (seconds after it), big (a one-word shout on
screen), hud ((small line, big line), seconds into the beat), sfx [(sound, seconds into the beat, gain)]."""


def feet(n):
    """Jump n is twice jump n - 1 and jump 1 is one foot: 2^(n-1) feet, in miles from ten miles up."""
    f = 2 ** (n - 1)
    return '%s FT' % format(f, ',') if f == 1 or f < 52800 else '%s MILES' % format(round(f / 5280), ',')


def J(n, at=0.0): return (('JUMP %d' % n, feet(n)), at)


def E(x=0.0): return ('end', x)                     # x seconds after the last word of the beat, where a plain number counts from its start


def HIC(**k): return dict(dict(say='Hic!', big=1, on=.26), **k)


STORIES = {
    # 2^31 feet is 406,720 miles: jump 32 is the first that gets past the Moon (238,900 miles away on average). Jump 17 is
    # 65,536 feet: an airliner is at about 35,000
    'hiccups': dict(beats=[
        ('n', "In this town, every jump goes *twice as high* as your last one.", [('hops', 1, dict(ft=[1, 2, 4, 8, 16, 32]))], {}),
        ('n', "So my mom quit at *nine*.", [('mom', 1, {})], {}),
        ('n', "Our basketball team has never *scored*.", [('gym', 1, {})], dict(sfx=[('tick', .5), ('tick', 1.0), ('tick', 1.5)])),
        ('n', "I was on nine too. Then I got the *hiccups*.", [('bed', 1, dict(ev=E(-.4)))], dict(sfx=[('pop', E(-.4), .9)])),
        ('red', "Hic!", [('hic', .46, {'in': 'bedroom', 'ev': .26}), ('roof', .54, {})], HIC(hold=1.0, hud=J(10, .26), sfx=[('hic', 0), ('boing', .26), ('crash', .46), ('whoosh', .8)])),
        ('n', "The doctor told me to hold my *breath*.", [('breath', 1, {})], {}),
        ('red', "Hic!", [('hic', 1, {'in': 'doctor', 'ev': .26})], HIC(hold=.85, hud=J(11, .26), sfx=[('hic', 0), ('boing', .26), ('crash', .46), ('thud', 1.0)])),
        ('n', "So the whole town tried to *scare* it out of me.", [('sneak', 1, {})], {}),
        ('crowd', "BOO!", [('boo', 1, dict(ev=.2))], dict(big=1, on=.2, hold=.4, hud=J(12, .2), sfx=[('boing', .2), ('whoosh', .3)])),
        ('n', "That is *also* a jump.", [('deadpan', 1, {})], dict(say='[deadpan] That is also a jump.')),
        ('n', "And when I landed, everybody *bounced*.", [('impact', 1, dict(ev=.42))], dict(on=.42, sfx=[('boom', .42, 1.2), ('crash', .45), ('whoosh', .8)])),
        ('n', "Which *counts*.", [('counts', 1, dict(ev=.25))], dict(say='[deadpan] Which counts.', hold=.35, sfx=[('ding', .25), ('ding', .33), ('ding', .41)])),
        ('n', "By Tuesday, my mom was passing *airplanes*.", [('plane', 1, {})], dict(hud=J(17), sfx=[('whoosh', .2)])),
        ('n', "By Friday, we hit the *Moon*.", [('moonhit', 1, dict(ev=E(-.4)))], dict(hud=J(32, E(-.4)), hold=.45, sfx=[('boom', E(-.4), 1.2)])),
        ('n', "So now the whole town *lives* there.", [('moonlife', 1, {})], dict(hold=.35, sfx=[('chime', .9, .7)])),
        ('n', "Everybody, except *Blue*.", [('alone', 1, {})], dict(pause=.1, hush=1)),
        ('n', "He's never jumped in his *life*.", [('gaze', 1, {})], dict(hush=1)),
        ('blue', "Wait for *me*!", [('first', 1, dict(ev=E(.02)))], dict(hold=1.0, hud=J(1, E(.02)), sfx=[('boing', E(.02), .5), ('thud', E(.46), .4)])),
        ('blue', "Hic!", [], HIC(hold=.3, hud=J(2, .26), sfx=[('hic', 0), ('boing', .26, .7)])),       # no shot of its own: `first` goes on (sh.hic), and the cut is the opening
    ]),
}
