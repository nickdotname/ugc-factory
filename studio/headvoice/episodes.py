"""VOICE IN OUR HEADS, the daily series of @psychedelic.station. An episode is data: the renderer (studio/headvoice_video.py) knows nothing about the plot.

The premise (approved by Dylan 2026-12-24): two brothers are tripping at grandma's funeral, at the microphone, and nobody can know. A kind voice speaks
inside both their heads. The top comment is what happens next: "grandma was ______" is read out loud the next day, and grandma and the room react.
Red (Santa hat) is Dylan, Blue (elf hat) is Nick (studio/duo.py). The joke of the whole series: only the viewer sees what grandma's portrait does.

WHEN something happens is written as an anchor: 'L9' the ninth line begins (from 0), 'L9.end' it ends, 'L9:just' that word is said, each with +/- seconds.
  lines     (who, words, how it is read, seconds of silence after). who: priest, red, blue (aloud or whispered), inner (the voice, never seen)
  hit       the moment the song's swell (`swell`, seconds in the song) lands on
  shots     (when, [(when, (x, y, zoom, roll))...], options). The camera glides between its places. options: far, soft (blur behind, in front),
            focus='gran', dim, clear (no petal over Red's face), real=True (what everybody else sees: no trip at all), pews, priest
  trip      (when, how far 0..1, how long the change takes to cross the room)
  act       (when, who, {what changes}): turn, tilt, dx, dy, lx, ly (the look), lid, low, brow, knit, mood, pupil, sweat, cup, plead, side, cheek, gape (a mouth held open) (art.REST)
  gran      (when, what, seconds). what: a name in GRAN (headvoice_video.py): shake, nod, laugh, wink, gasp, eyeroll, gone, proud, look
  room      (when, {breath, bow, grow, shake, petals}, seconds the change takes)
  hold      (from, to): time stops for everything but grandma
  say       words printed big: (from, to, rows, sizes)

Rules: never a drug, a dose or anybody taking anything; no sign of a real religion; grandma is loved and always right; the priest is kind;
the only thing ever asked for is the top comment. Day 2 is `aloud()` below: see docs/brain/headvoice.md."""
SONG, SWELL = 'wont-be-the-same-again', 27.04                # its long quiet beginning; the band comes in here

WIDE, IN = (540, 960, 1.0, 0), (540, 985, 1.07, 0)
PAIR, RED1, BLUE1 = (540, 1120, 1.42, 0), (372, 1105, 1.80, 0), (712, 1080, 1.72, 0)
GRAN1, GRAN2 = (540, 752, 2.08, 0), (540, 744, 2.2, 0)

HOOK = ("tripping at", "grandma's funeral.", 'nobody can know.')
END = ('grandma was', 'top comment gets read', 'out loud tomorrow')

E = {}
E[1] = dict(
    song=SONG, swell=SWELL, hit='L9.end+.30', tail=3.1, hook='L1',
    lines=[
        ('priest', 'And now... a few words from her grandsons.', '[solemn, gentle, in a quiet church]', .35),
        ('red', 'Grandma was...', '[nervous, speaking up at a microphone]', 2.55),
        ('blue', 'Say something.', '[whispering, urgent]', .22),
        ('red', 'The flowers are breathing.', '[whispering, scared and amazed]', .40),
        ('blue', 'Say something ELSE.', '[whispering through his teeth]', .75),
        ('inner', 'Hello.', '[very close and calm, almost a whisper, warm, slow]', 1.15),
        ('blue', 'Did you hear that?', '[whispering, frozen]', .18),
        ('red', "It's in my head.", '[whispering]', .30),
        ('blue', "It's in mine too.", '[whispering, more scared]', .60),
        ('inner', 'I can help. Just say what I say.', '[very close and calm, slow, friendly]', 3.15),
        ('priest', 'Take your time, boys.', '[kindly, from across the room]', .50),
        ('red', 'Grandma was WHAT?', '[whispering, desperate]', .35)],
    shots=[
        ('0', [('0', WIDE), ('L1-.1', IN)], dict(pews=True)),
        ('L1-.12', [('L1-.12', (400, 1090, 1.50, 0)), ('L1.end+.75', (385, 1100, 1.62, -1.2))], dict(far=5)),
        ('L1.end+.75', [('L1.end+.75', (105, 1040, 2.35, 0)), ('L2-.1', (85, 1050, 2.85, 2))], dict(soft=6)),
        ('L2-.1', [('L2-.1', (560, 1110, 1.44, 0)), ('L3-.05', (560, 1110, 1.50, 0))], dict(far=4)),
        ('L3-.05', [('L3-.05', (300, 1090, 1.45, -1.5)), ('L4-.1', (320, 1100, 1.62, -2.5))], dict(far=2)),
        ('L4-.1', [('L4-.1', (585, 1105, 1.50, 1)), ('L5-.35', (610, 1105, 1.60, 1.5))], dict(far=4)),
        ('L5-.35', [('L5-.35', (540, 930, 1.08, 0)), ('L6-.1', (540, 960, 1.24, 0))], dict(pews=True)),
        ('L6-.1', [('L6-.1', PAIR), ('L8-.12', (540, 1110, 1.56, 1.5))], dict(far=5)),
        ('L8-.12', [('L8-.12', (700, 1090, 1.72, 1.5)), ('L9-.25', (700, 1090, 1.84, 2.5))], dict(far=7)),
        ('L9-.25', [('L9-.25', (540, 1040, 1.36, 0)), ('L9:just-.15', (540, 1030, 1.42, 0)), ('L9:say+.45', GRAN1), ('L10-.05', GRAN1)], dict(focus='gran', dim=('L9:just', 'L9.end+.1'))),
        ('L10-.05', [('L10-.05', IN), ('L11-.15', (560, 975, 1.12, 0))], dict(real=True, pews=True)),
        ('L11-.15', [('L11-.15', (350, 1090, 1.50, 0)), ('L11.end', (350, 1075, 2.02, 2.5))], dict(far=8, clear=True)),
        ('L11.end+.3', [('L11.end+.3', (540, 830, 1.40, 0)), ('end', (540, 822, 1.46, 0))], dict(focus='gran', soft=5, card=True))],
    trip=[('L1.end+.55', .24, 1.6), ('L5+.05', .56, 1.3), ('L9+.05', .80, 1.2), ('L9:just', .88, 1.0), ('L11-.2', 1., .01)],
    room=[('L1.end+.55', dict(breath=.75), .8), ('L3', dict(breath=1.), .5), ('L11', dict(breath=.8, grow=.5, petals=1.), 1.)],
    gran=[('L9.end+.28', 'shake', 2.75), ('L11.end+1.9', 'wink', .7)],
    hold=[('L9.end+.12', 'L10-.05')],
    act=[
        ('0', 'red', dict(lid=.0, pupil=1., mood=.35, sweat=0., ly=-.05, low=.0)), ('0', 'blue', dict(lid=.0, pupil=.9, mood=.45, side=.15)),
        ('0', 'priest', dict(turn=-.35, lx=-.35, ly=.1, mood=.55, lid=.34, tilt=-2, brow=.35)), ('L0:grandsons', 'priest', dict(turn=-.8, lx=-.8, tilt=-5, brow=.4)),
        ('L0:grandsons+.1', 'red', dict(turn=.55, lx=.9, mood=-.1)), ('L0:grandsons+.2', 'blue', dict(turn=-.55, lx=-.9, mood=-.1)),
        ('L1-.35', 'red', dict(turn=0, lx=0, ly=.25, dy=10, dx=22, mood=.1, brow=.45, lid=.06, sweat=.6)), ('L1-.2', 'blue', dict(turn=-.3, lx=-.6, mood=.35, brow=.3)),
        ('L1.end+.02', 'red', dict(lx=.1, ly=-.1, mood=-.35, brow=.6, knit=.5, sweat=1.)), ('L1.end+.42', 'red', dict(turn=-.75, lx=-1., ly=.2, brow=.9, knit=.2, lid=0., pupil=.1, mood=-.1, cheek=.2)),
        ('L2-.25', 'blue', dict(turn=-.7, lx=-1., cup=1., side=-.5, mood=-.2, knit=.5, dx=-16, tilt=-5, brow=.1, lid=.14)), ('L2-.2', 'red', dict(turn=-.7, lx=-1., pupil=.1)),
        ('L3-.2', 'red', dict(turn=-.45, lx=-.95, ly=.15, side=.5, tilt=5, dx=14, brow=1., knit=.35, pupil=1.)), ('L3:breathing', 'red', dict(turn=.1, lx=.7, ly=.0, tilt=7)),
        ('L4-.2', 'blue', dict(turn=.05, lx=-.9, mood=.8, side=-.3, knit=.9, brow=-.2, low=.22, lid=.2, tilt=0, dx=-6)), ('L4-.1', 'red', dict(turn=.25, lx=.8, mood=-.4, side=0, tilt=0, dx=0, cup=0)),
        ('L4.end+.2', 'blue', dict(cup=0., low=0.)), ('L4.end+.25', 'red', dict(turn=0, lx=0, mood=.3, brow=.2, knit=0)),
        ('L5+.12', 'red', dict(brow=1.2, lid=0., pupil=.0, ly=-.7, lx=.15, mood=-.2, dy=-14, knit=0, sweat=1.)), ('L5+.18', 'blue', dict(brow=1.2, lid=0., pupil=.0, ly=-.7, lx=-.1, mood=-.2, dy=-14, knit=0, side=0, turn=0, sweat=.8)),
        ('L5.end+.45', 'red', dict(lx=.9, ly=0, dy=0)), ('L5.end+.45', 'blue', dict(lx=-.9, ly=0, dy=0)),
        ('L6-.15', 'blue', dict(turn=-.65, lx=-.8, pupil=.3, knit=.5, brow=.7, mood=-.35, side=-.2)), ('L6', 'red', dict(turn=.6, lx=.8, knit=.4, brow=.8, mood=-.3)),
        ('L7-.1', 'red', dict(ly=-.55, turn=.35, lx=.4, tilt=4, pupil=.7, low=.1)), ('L8-.2', 'blue', dict(turn=-.25, lx=-.2, ly=-.6, brow=1.1, knit=.6, pupil=.2, sweat=1., mood=-.55)), ('L8.end', 'blue', dict(lx=-.9, ly=0)),
        ('L9', 'red', dict(turn=0, lx=0, ly=-.8, tilt=0, brow=.9, knit=.45, mood=.1, pupil=.9, low=0)), ('L9+.1', 'blue', dict(turn=0, lx=0, ly=-.8, tilt=0, brow=.9, knit=.45, mood=.1, pupil=.9)),
        ('L9:just-.2', 'red', dict(mood=.6, knit=0, brow=.6)), ('L9:just-.1', 'blue', dict(mood=.6, knit=0, brow=.6)),
        ('L10-.3', 'priest', dict(turn=-.6, lx=-.7, mood=.6, lid=.3, tilt=-7, brow=.5)), ('L10-.3', 'red', dict(ly=0, lx=0, mood=.55, brow=.3, pupil=1., dx=0)), ('L10-.3', 'blue', dict(ly=0, lx=0, mood=.75, brow=.3, pupil=1., low=.1)),
        ('L10.end', 'blue', dict(turn=.5, lx=.9)), ('L11-.3', 'red', dict(turn=0, lx=0, ly=.05, brow=.5, knit=.8, mood=-.4, dx=0, side=0, lid=.02, pupil=.6)), ('L11-.1', 'blue', dict(turn=-.6, lx=-.9, mood=-.4)),
        ('L11:what-.12', 'red', dict(plead=1., brow=1.3, pupil=.05, lid=0., knit=.9, tilt=-4, dy=-10)), ('L11:what+.05', 'red', dict(gape=1.)), ('L11.end+.3', 'red', dict(gape=0.))],
    caption="my brother and i are tripping at grandma's funeral and nobody can know")


def aloud(words, says='shake', does=None, react="She heard that.", more='Keep going.', act=('grow', 1.)):
    """Day 2 and every day after: yesterday's top comment, read out at the microphone, then what grandma and the room do about it.
    words: the comment as it finishes "Grandma was ..." (its own words, trimmed; no name, no @). says: what the portrait does (GRAN). act: the room."""
    w = words.strip().rstrip('.!'); return dict(
        song=SONG, swell=SWELL, hit='L1.end+.25', tail=3.1, hook='L1', hooks=('you said it.', 'he has to read it', 'out loud.'), end=('grandma was also', 'top comment gets read', 'out loud tomorrow'),
        lines=[('inner', 'Just say what I say.', '[very close and calm, slow, friendly]', .45), ('red', 'Grandma was... %s.' % w, '[nervous, reading aloud at a microphone, then regretting it]', 3.0),
               ('blue', react, '[whispering, frozen]', .35), ('inner', more, '[very close and calm, delighted]', .7), ('priest', 'Beautiful.', '[moved, kindly]', .5)],
        shots=[('0', [('0', WIDE), ('L1-.1', IN)], dict(pews=True)), ('L1-.1', [('L1-.1', (400, 1090, 1.50, 0)), ('L1.end', (380, 1095, 1.76, -1.5))], dict(far=6)),
               ('L1.end', [('L1.end', GRAN1), ('L2-.1', GRAN2)], dict(focus='gran', soft=6, dim=('L1.end-.1', 'L1.end+.2'))), ('L2-.1', [('L2-.1', PAIR), ('L3-.2', (560, 1110, 1.56, 1.5))], dict(far=5)),
               ('L3-.2', [('L3-.2', (540, 930, 1.08, 0)), ('L4-.1', (540, 960, 1.24, 0))], dict(pews=True)), ('L4-.1', [('L4-.1', IN), ('L4.end+.3', (560, 975, 1.12, 0))], dict(real=True, pews=True)),
               ('L4.end+.3', [('L4.end+.3', (540, 830, 1.40, 0)), ('end', (540, 822, 1.46, 0))], dict(focus='gran', soft=5, card=True))],
        trip=[('0', .5, .01), ('L1.end+.2', .85, 1.2), ('L3', 1., 1.2)], room=[('0', dict(breath=.7), .1), ('L1.end+.4', dict([act]), 1.2)], gran=[('L1.end+.25', says, 2.6), ('L4.end+1.7', 'wink', .7)] + list(does or []), hold=[],
        act=[('0', 'red', dict(lid=0., pupil=.8, mood=.2, ly=-.5, brow=.6, sweat=.8)), ('0', 'blue', dict(lid=0., pupil=.8, mood=.3, ly=-.5, brow=.6)), ('0', 'priest', dict(turn=-.6, lx=-.6, mood=.4, lid=.25)),
             ('L1-.3', 'red', dict(ly=.4, dy=8, dx=22, knit=.4, mood=0.)), ('L1-.1', 'blue', dict(turn=-.5, lx=-.8, ly=0)), ('L1.end-.1', 'red', dict(brow=1.2, knit=.8, ly=0, mood=-.6, pupil=.1, dy=0)), ('L1.end', 'blue', dict(brow=1.2, pupil=.1, mood=-.4)),
             ('L2-.2', 'blue', dict(cup=1., side=-.4, tilt=-5, dx=-14, knit=.6)), ('L2', 'red', dict(turn=.6, lx=.8)), ('L2.end+.2', 'blue', dict(cup=0., tilt=0, dx=0, side=0)), ('L3+.1', 'red', dict(turn=0, lx=0, ly=-.7, mood=-.2)), ('L3+.1', 'blue', dict(turn=0, lx=0, ly=-.7)),
             ('L4-.3', 'red', dict(ly=0, mood=.6, knit=0, pupil=1.)), ('L4-.3', 'blue', dict(ly=0, mood=.7, knit=0, pupil=1.)), ('L4-.2', 'priest', dict(mood=.8, tilt=-7, lid=.4))],
        caption='yesterday you finished the sentence. today he had to read it out loud')


# Day 2 (2026-12-27). The top comment under day 1 (8 likes): "Grandma was as high as a kite you can see her surfing planes". Dylan on the first cut, where
# she only flew past: "not enough really happens ... something else needs to happen so it's actually entertaining". So she steals Blue's hat, the priest
# sees that it is gone, she takes them flying on the drop, and the room sees two men being aeroplanes. In the real room her portrait has the hat on.
# Her voice is the voice in their heads (cast.py), nobody has said so yet.
# Dylan again: "shouldn't just be about what they say, more intense and better story/control": so it ends on a knock from inside the casket that everybody
# hears, his hat coming out of it, and a question about what SHE does (Dylan: "make it about what grandma does, not what they do"). From here on the top comment is what happens, not a word in a sentence.
E[2] = dict(
    song=SONG, swell=SWELL, hit='L5-.15', tail=5.0, hook='L1', hooks=('you said it.', 'he has to read it', 'out loud.'), end=('what does grandma do?', 'the top comment', 'happens tomorrow'),
    lines=[('inner', 'Just say what I say.', '[very close and calm, slow, friendly]', .40),
           ('red', 'Grandma was... as high as a kite. You can see her surfing planes.', '[nervous, reading aloud at a microphone, then regretting it]', 4.25),
           ('blue', 'She took my hat.', '[whispering, frozen]', .55),
           ('priest', 'Son... where did your hat go?', '[kindly, puzzled, from across the room]', .75),
           ('gran', 'Get on, boys!', '[delighted, calling out loudly over an aeroplane engine]', .55),
           ('red', "We're supposed to be at your funeral!", '[screaming over the wind, terrified and thrilled]', .22),
           ('gran', 'So am I!', '[shouting, laughing with joy]', 3.6),
           ('priest', 'Boys?', '[quiet, worried, in a silent church]', 2.35),
           ('blue', 'Tell me you heard that.', '[whispering, terrified, barely moving his lips]', .5),
           ('priest', 'I heard that.', '[whispering, frozen with fear]', 1.25)],
    shots=[('0', [('0', WIDE), ('L1-.1', IN)], dict(pews=True)),
           ('L1-.1', [('L1-.1', (400, 1090, 1.50, 0)), ('L1.end', (380, 1095, 1.76, -1.5))], dict(far=6)),
           ('L1.end', [('L1.end', GRAN1), ('L1.end+1.15', GRAN2)], dict(focus='gran', soft=6, dim=('L1.end-.1', 'L1.end+.2'))),
           ('L1.end+1.15', [('L1.end+1.15', (540, 930, 1.04, 0)), ('L2-.15', (560, 960, 1.14, 0))], dict(pews=True)),
           ('L2-.15', [('L2-.15', (700, 1050, 1.62, 1.5)), ('L3-.1', (700, 1040, 1.78, 2.5))], dict(far=6)),
           ('L3-.1', [('L3-.1', (640, 960, 1.16, 0)), ('L3.end+.5', (680, 950, 1.30, 0))], dict(real=True, pews=True)),
           ('L3.end+.5', [('L3.end+.5', (540, 930, 1.04, 0)), ('L5-.2', (560, 950, 1.12, 0))], dict(pews=True)),
           ('L5-.2', [('L5-.2', IN), ('L7-.9', IN)], dict(sky=True)),
           ('L7-.9', [('L7-.9', (540, 1010, .82, 0)), ('L7.end+.75', (540, 1020, .87, 0))], dict(real=True, pews=True, arms=True)),
           ('L7.end+.75', [('L7.end+.75', (540, 1330, 1.30, 0)), ('L8-.15', (540, 1340, 1.46, 0))], dict(real=True, box=True)),
           ('L8-.15', [('L8-.15', (560, 1120, 1.42, 0)), ('L9-.2', (590, 1100, 1.54, 0))], dict(real=True, box=True)),
           ('L9-.2', [('L9-.2', (770, 1010, 1.34, 0)), ('L9.end+.3', (800, 1000, 1.44, 0))], dict(real=True, box=True)),
           ('L9.end+.3', [('L9.end+.3', (540, 1470, 1.12, 0)), ('L9.end+2.1', (660, 1560, 1.42, 0))], dict(real=True, box=True)),
           ('L9.end+2.1', [('L9.end+2.1', (540, 1215, .96, 0)), ('end', (540, 1235, 1.03, 0))], dict(box=True, card=True))],
    trip=[('0', .5, .01), ('L1.end+.2', .85, 1.2), ('L4', 1., 1.2), ('L9.end+2.1', .6, 1.4)], room=[('0', dict(breath=.7), .1), ('L1.end+.4', dict(petals=.6), 1.2)], hold=[],
    gran=[('L1.end-.02', 'away', 9.)], back='L7-.9', knocks=['L7.end+.95', 'L7.end+1.35', 'L7.end+1.75'], creak='L9.end+.55', card=-930, steal='L1.end+2.30', loop=('L6.end+.25', 1.9),
    surf=[('L1.end+1.35', 1.55, 'out'), ('L1.end+3.0', 1.1, 'near'), ('L3.end+.55', 9., 'hover')],
    act=[('0', 'red', dict(lid=0., pupil=.8, mood=.2, ly=-.5, brow=.6, sweat=.8)), ('0', 'blue', dict(lid=0., pupil=.8, mood=.3, ly=-.5, brow=.6)), ('0', 'priest', dict(turn=-.6, lx=-.6, mood=.4, lid=.25)),
         ('L1-.3', 'red', dict(ly=.4, dy=8, dx=22, knit=.4, mood=0.)), ('L1-.1', 'blue', dict(turn=-.5, lx=-.8, ly=0)), ('L1.end-.1', 'red', dict(brow=1.2, knit=.8, ly=0, mood=-.6, pupil=.1, dy=0, dx=0)), ('L1.end', 'blue', dict(brow=1.2, pupil=.1, mood=-.4)),
         ('L1.end+1.4', 'red', dict(turn=-.6, lx=-1., ly=-.7)), ('L1.end+1.4', 'blue', dict(turn=-.6, lx=-1., ly=-.7)), ('L1.end+2.0', 'red', dict(turn=.6, lx=1.)), ('L1.end+2.1', 'blue', dict(turn=.6, lx=1.)), ('L1.end+2.35', 'blue', dict(ly=-1., lx=.2, brow=1.4, pupil=0., dy=14)),
         ('L1.end+3.0', 'red', dict(turn=.7, lx=1.)), ('L1.end+3.6', 'red', dict(turn=-.7, lx=-1.)),
         ('L2-.2', 'blue', dict(turn=0, lx=-.1, ly=-.9, brow=1.1, knit=.8, dy=0, pupil=.2, mood=-.5, sweat=1.)), ('L2.end', 'blue', dict(turn=-.6, lx=-.9, ly=0)), ('L2-.1', 'red', dict(turn=.6, lx=.9, ly=-.5, brow=1.1)),
         ('L3-.2', 'priest', dict(turn=-.6, lx=-.7, ly=.1, mood=.1, knit=.6, brow=.6, lid=.1, tilt=-7)), ('L3-.1', 'blue', dict(turn=.5, lx=.9, ly=0, mood=-.3, knit=.2)), ('L3-.1', 'red', dict(turn=.6, lx=.9, ly=0, mood=-.4)), ('L3.end+.1', 'red', dict(turn=0., lx=0., pupil=0., mood=-.7)), ('L3.end+.1', 'blue', dict(turn=0., lx=0., pupil=0., mood=-.7)),
         ('L4-.2', 'red', dict(turn=.8, lx=1., ly=-.3, brow=1.3)), ('L4-.2', 'blue', dict(turn=.7, lx=1., ly=-.3, brow=1.3)),
         ('L7-1.3', 'red', dict(turn=0, lx=0, ly=0, lid=1., mood=1., brow=.5, knit=0, tilt=-7, cheek=.9, sweat=0.)), ('L7-1.3', 'blue', dict(turn=0, lx=0, ly=0, lid=1., mood=1., brow=.5, knit=0, tilt=-7, cheek=.9, sweat=0.)), ('L7-.9', 'priest', dict(turn=-.7, lx=-.8, ly=.1, mood=-.35, brow=1.2, knit=.7, lid=0., tilt=0)),
         ('L7.end+.2', 'red', dict(lid=0., pupil=0., mood=-.5, brow=1.2, tilt=0)), ('L7.end+.3', 'blue', dict(lid=0., pupil=0., mood=-.5, brow=1.2, tilt=0)),
         *[('L7.end+1.0', w, dict(ly=1., pupil=0., knit=.6, mood=-.8, sweat=1.)) for w in ('red', 'blue')], ('L7.end+1.0', 'priest', dict(ly=.9, lx=-.6, mood=-.7, brow=1.3)),
         ('L8+.1', 'blue', dict(lx=.9, ly=-.1, turn=.35)), ('L8.end', 'red', dict(lx=.9, ly=-.2, turn=.5)), ('L9.end', 'red', dict(turn=0, lx=0, ly=1.)), ('L9.end', 'blue', dict(turn=0, lx=0, ly=1.)), ('L9.end', 'priest', dict(ly=1.))],
    caption='grandma took his hat. now something is knocking')


# Day 3 (2026-12-28). Two comments become one film: "Like lebron" (under day 1) and "Grandma starts rapping at her funeral!" (under day 2). No player is drawn
# or named beyond the comment itself: she has a basketball, her own lid as the board and the funeral wreath as the hoop. Every spoken line was already paid
# for (voice/ep3 is joined out of older readings: the notes in docs/brain/headvoice.md), so she answers the knock with "Some of us are trying to SLEEP!".
# The verse is Subway Maintenance's, confirmed words on proven times; `rap` is what the renderer needs of it, 'S59.6' is an anchor in the song's own seconds.
PILE = (540, 1235, 1.03, 0)
E[3] = dict(
    song='subway-maintenance', swell=54.68, hit='L4.end+.32', tail=5.0, lead=1.05, hook='L1', hooks=('you said it.', 'so grandma does it.'), end=('what does grandma do?', 'the top comment', 'happens tomorrow'),
    rap=dict(words=(54.7, 69.75), intro=3.0, quiet='L3.end+2.05'),
    said=[('Like lebron', '0', 'L1-.06', 458, 74), ('Grandma starts rapping at her funeral! \U0001F525', '0', 'L1-.06', 648, 62), ('Like lebron', 'L1.end+.12', 'L2-.12', 372, 84), ('Grandma starts rapping at her funeral! \U0001F525', 'L4-.05', 'L4:words-.1', 372, 62)],
    lines=[('red', "Who's there?", '[already read: tale, 12-24]', .30),
           ('gran', 'Some of us are trying to SLEEP!', '[already read: dialogue, 12-25]', 1.95),
           ('blue', 'Nope.', '[already read: blox, 12-23]', .30),
           ('priest', "She can. That's the problem.", '[already read: test, 12-23]', 6.25),
           ('priest', 'And now... a few words from her.', '[episode 1, cut before "grandsons"]', .32 + 15.70),
           ('priest', 'Beautiful, boys.', '[already read: headvoice, 12-27]', 1.75),
           ('red', "Don't let go!", '[already read: blox, 12-24]', .3)],
    shots=[('0', [('0', PILE), ('L1-.06', (540, 1200, 1.10, 0))], dict(box=True)),
           ('L1-.06', [('L1-.06', (540, 1130, 1.02, 0)), ('L1.end', (540, 1120, 1.14, 0)), ('L1.end+.5', (560, 1090, 1.20, 0)), ('L2-.1', (570, 1080, 1.26, 0))], dict(do='rise')),
           ('L2-.1', [('L2-.1', (745, 1070, 1.84, 1.5)), ('L3-.1', (745, 1060, 1.98, 2.5))], dict(far=6)),
           ('L3-.1', [('L3-.1', (860, 960, 1.66, 0)), ('L3.end+.2', (870, 950, 1.84, 0))], dict(nofig=True)),
           ('L3.end+.2', [('L3.end+.2', (540, 1180, .98, 0)), ('L3.end+.95', (560, 1090, 1.04, 0))], dict(do='leap')),
           ('L3.end+.95', [('L3.end+.95', (540, 1070, 1.20, 0)), ('L3.end+1.95', (540, 1060, 1.30, 0))], dict(do='pewfaces')),
           ('L3.end+1.95', [('L3.end+1.95', (300, 900, 1.20, -2)), ('L3.end+3.1', (470, 850, 1.10, 1)), ('L3.end+4.2', (500, 840, 1.16, 1.5)), ('L3.end+4.7', (690, 860, 1.30, 0)), ('L3.end+6.15', (720, 900, 1.36, 0))], dict(do='flight')),
           ('L4-.1', [('L4-.1', (860, 960, 1.60, 0)), ('L4:words-.12', (865, 950, 1.72, 0))], dict(nofig=True, do='words')),
           ('L4:words-.12', [('L4:words-.12', (540, 1090, 1.24, 0)), ('L4.end+.32', (540, 1080, 1.36, 0))], dict(do='words')),
           ('S54.68', [('S54.68', (540, 1060, 1.42, 0)), ('S57.0', (540, 1070, 1.58, 1.5))], dict(do='verse')),
           ('S57.0', [('S57.0', (430, 1110, 1.30, -2)), ('S59.55', (440, 1100, 1.42, -3))], dict(do='platter')),
           ('S59.55', [('S59.55', (540, 1180, .98, 0)), ('S61.85', (540, 1150, 1.10, 0))], dict(do='ontop')),
           ('S61.85', [('S61.85', (540, 1090, 1.38, 0)), ('S64.42', (540, 1085, 1.54, -1.5))], dict(do='between')),
           ('S64.42', [('S64.42', (540, 1010, 2.05, 2)), ('S65.95', (540, 1010, 2.25, -2))], dict(do='verse')),
           ('S65.95', [('S65.95', (500, 980, 1.0, -1)), ('S67.88', (560, 960, 1.10, 1))], dict(do='surfing')),
           ('S67.88', [('S67.88', (640, 1010, 1.10, 0)), ('S69.2', (700, 990, 1.16, 0)), ('S70.1', (760, 970, 1.30, 0))], dict(do='bonk')),
           ('S70.1', [('S70.1', (670, 1040, 1.14, 0)), ('L5.end+.2', (680, 1040, 1.20, 0)), ('L5.end+.55', (540, 1215, .96, 0)), ('L6-.3', (560, 1215, .98, 0))], dict(real=True, box=True, shut=True, do='after')),
           ('L6-.3', [('L6-.3', (540, 960, 1., 0)), ('end', (540, 960, 1., 0))], dict(do='hill', card=True))],
    trip=[('0', .6, .01), ('L1-.06', .85, 1.0), ('L3.end+1.0', 1., 1.2)], room=[('0', dict(breath=.8, petals=.6), .1), ('S54.68', dict(breath=1., grow=.3), .4)], hold=[('L3.end+3.15', 'L3.end+4.15')],
    gran=[('0', 'away', 90.)], back='end', steal='0', creak='0', creaked=3., knocks=['.22', '.50', '.78'], bounce=['L1.end+1.75'], card=-930, roll='L5.end+.40', bob=('S56.7', 'S69.3', 'red', 'blue', 'priest'),
    fx=[('L1-.08', 'bang', .75), ('L1.end+.12', 'tap', .30), ('L1.end+.98', 'whoosh', .10), ('L3.end+.42', 'whoosh', .34), ('L3.end+1.0', 'gasp', .30), ('L3.end+1.1', 'whoosh', .22), ('L3.end+1.95', 'air', .26), ('L3.end+2.6', 'heart', .5), ('L3.end+3.45', 'heart', .5), ('L3.end+4.05', 'whoosh', .30), ('L3.end+4.7', 'slam', .85), ('L3.end+4.97', 'ball', .6), ('L3.end+5.65', 'ball', .3),
        ('L4-.05', 'tap', .30), ('L4:words+.12', 'feedback', .05), ('S69.31', 'bonk', .38), ('L5.end+.42', 'squeak', .12), ('L5.end+1.0', 'squeak', .12)],
    act=[*[('0', w, dict(lid=0., pupil=0., brow=1.2, knit=.6, mood=-.8, sweat=1., ly=1.)) for w in ('red', 'blue')], ('0', 'priest', dict(turn=-.5, lx=-.6, ly=.9, brow=1.3, mood=-.7, lid=0., pupil=.1)),
         ('L0-.1', 'red', dict(tilt=5, dy=10)), ('L0+.3', 'blue', dict(lx=-.8, turn=-.4, ly=.3)),
         *[('L1-.02', w, dict(dx=q, turn=-q / 110, lx=-q / 90, ly=.1, brow=1.4, pupil=0., mood=-.7, tilt=q / 12, dy=0)) for w, q in (('red', -78), ('blue', 78))], ('L1-.02', 'priest', dict(ly=.4, lx=-.8)),
         ('L1.end+.2', 'red', dict(ly=-.7, lx=.5, brow=.9)), ('L1.end+.2', 'blue', dict(ly=-.7, lx=-.5, brow=.9)), ('L1.end+1.0', 'red', dict(ly=.2, lx=1.)), ('L1.end+1.0', 'blue', dict(ly=.2, lx=-.4)),
         ('L2-.2', 'blue', dict(dx=0, tilt=-3, turn=-.4, lx=-.7, ly=.1, lid=.38, low=.2, brow=0., knit=.4, mood=-.4, pupil=.5, sweat=0.)), ('L2-.2', 'red', dict(dx=0, turn=.4, lx=.6)),
         ('L3-.2', 'priest', dict(turn=-.4, lx=-.8, ly=.1, lid=.40, brow=.1, knit=.3, mood=-.2, tilt=-4)), ("L3:that's", 'priest', dict(lx=.0, turn=0., ly=.0, lid=.46)), ("L3:that's+.2", 'blue', dict(turn=.6, lx=1.)),
         ('L3.end+.1', 'red', dict(dx=-78, turn=.7, ly=-.4, brow=1.3, pupil=.1, lid=0.)), ('L3.end+.1', 'blue', dict(dx=78, turn=-.7, lx=-.9, ly=-.4, brow=1.3, pupil=.1, lid=0., low=0.)), ('L3.end+.2', 'priest', dict(turn=-.6, lx=-.9, ly=-.5, lid=0., brow=1.3)), *[('L3.end+.5', w, dict(ly=-1.)) for w in ('red', 'blue')],
         ('L4-.3', 'priest', dict(turn=-.2, lx=-.3, ly=0., lid=.36, brow=.4, knit=0., mood=.1, tilt=0)), ('L4-.3', 'red', dict(dx=-96, turn=.7, lx=1., ly=-.1, mood=-.3, knit=.2, pupil=.6)), ('L4-.3', 'blue', dict(dx=96, turn=-.7, lx=-1., ly=-.1, mood=-.3, knit=.2, pupil=.6)), ('L4.end-.1', 'priest', dict(turn=-.7, lx=-.9, tilt=-5, mood=.4)),
         *[('S55.2', w, dict(brow=1.3, pupil=.2, mood=0., knit=0.)) for w in ('red', 'blue')], *[('S57.4', w, dict(brow=.9, pupil=.9, mood=.7, sweat=0.)) for w in ('red', 'blue')], ('S55.2', 'priest', dict(mood=.5, brow=.9)),
         *[('S59.6', w, dict(ly=-.6, lid=.1, mood=.9)) for w in ('red', 'blue')], *[('S63.2', w, dict(ly=0., lx=0., turn=0., brow=1.3, pupil=.0, lid=0., mood=-.8, knit=.5, sweat=1.)) for w in ('red', 'blue')], *[('S63.95', w, dict(lid=1.)) for w in ('red', 'blue')], *[('S64.4', w, dict(lid=.1, pupil=.8, mood=.9, knit=0., sweat=0.)) for w in ('red', 'blue')], *[('S64.4', w, dict(lx=q, turn=q * .7)) for w, q in (('red', 1.), ('blue', -1.))],
         ('S69.35', 'red', dict(turn=.8, lx=1., ly=-.2, brow=1.3, pupil=.1, lid=0., mood=-.5)), ('S69.35', 'blue', dict(turn=.8, lx=1., ly=-.2, brow=1.3, pupil=.1, lid=0., mood=-.5)),
         *[('S70.0', w, dict(dx=0, turn=0., lx=0., ly=0., brow=.9, pupil=.6, mood=.5, sweat=1., knit=0.)) for w in ('red', 'blue')], ('S70.0', 'red', dict(gape=.5)), ('S70.0', 'blue', dict(gape=.4)), *[('L5+.1', w, dict(gape=0., lx=.9, turn=.4)) for w in ('red', 'blue')],
         *[('L5.end+.45', w, dict(turn=0., lx=0., ly=1., brow=1.3, pupil=0., mood=-.6, knit=.5)) for w in ('red', 'blue')], *[('L5.end+.95', w, dict(turn=.7, lx=1., ly=.5)) for w in ('red', 'blue')]],
    caption="tripping at grandma's funeral, part 3. she was only supposed to be in the picture")
