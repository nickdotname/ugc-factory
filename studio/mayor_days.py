"""The days of "the comments are the mayor" (style `mayor`, @what.if.town, 2026-12-24; script approved by Dylan). Day 1: the mayor quits and
leaves the town to the comments. Every day after it: the top comment is the law, the town lives with it for about 20 seconds, one thing
goes wrong. How to make a day in under an hour: docs/brain/playbooks/mayor-day.md.

A day is data. `beats` are townlaw_stories.py's: (who, text, [(shot, share of the beat, {data})], extra). The shots are DO in
animkit/skills/blox/mayor_kit.js; a street shot says which LAW is in force and WHO is on the street:
    who: [[bit, x, z, speed, {options}]]    speed < 0 goes left. Lanes: 5 to 12 the near pavement, -3 to 3 the road, -7 to -5 the far pavement
The song's drop is `cue`; the beat with gap=0 begins on it, and that is noon: the second the law starts. `strikes`: the hits of the record before
it, on which the clock strikes and everybody stops; `dip`: the song 7 dB under for those, so that the drop is the landing. `read`: studio/mayor_reads/<read>.mp3 and .json (ElevenLabs, bought once, kept here)."""

# law: (what a comment might ask, what the picture does, a thing that can go wrong). Each is LAWS.<name> in mayor_kit.js; a test holds the two together
LAWS = {
    'backwards': ('everybody walks backwards', 'the town rewinds: people, bus, band, beasts, the clock', 'day 1: nobody can stop it'),
    'float': ('gravity is optional / everyone floats', 'people and things drift up, each to its own height, the bus too', 'Red does not stop rising ({"k": 4})'),
    'whisper': ('everybody has to whisper', 'tiptoes, a finger on the lips, "shh" over heads', 'the marching band is on its way ({"law": "none"})'),
    'dogs': ('everyone is a dog', 'every person is a dog in their own colours; the dog walks a man', 'the one who is still a man (Blue) has thirty leads to hold'),
    'lava': ('the floor is lava', 'the ground glows, everybody jumps between two crates', 'Grandma is far too good at it'),
    'tiny': ('everyone is tiny', 'people a third of their size; pigeons, hen and bus are not', 'the pigeons have noticed'),
    'bighead': ('everyone has a huge head', 'heads two and a half times as big, pumping with the kick', 'nobody fits through a door'),
    'upside': ('everyone walks on their hands', 'the whole street upside down', 'the ice cream'),
    'dance': ('nobody may stop dancing', 'everybody and everything on the beat', 'the robber and the policeman, together'),
    'freeze': ('nobody is allowed to move', 'statues; only things and eyes go on', 'the bus had already set off ({"law": "none"})'),
    'slow': ('everything in slow motion', 'the town at a sixth of its speed', 'one runner never heard ({"law": "none"})'),
    'hop': ('you may only jump', 'one hop every two beats, the whole town at once', 'the bus hops on the other beat'),
}
STRIKES = [-.888, -.678, -.449]                     # Myth of Sisyphus: 40.288, 40.498 and 40.727 before the drop at 41.176 (drum stem)
DROP = 41.176

# the street at noon, as everybody stands when the clock strikes twelve
NOON = [['band', 3.0, 9.6, 1.6], ['dogwalk', -3.4, 6.0, 1.9], ['bus', -1.0, -1.7, 2.6], ['robbery', -4.6, -6.6, 1.7], ['hen', 1.9, 1.6, -.9], ['pigeons', -1.0, 13.2, .4, {'n': 4}], ['flier', 6.6, 11.2, 1.2, {'z': -2, 's': 1.5}],
        ['cone', 5.6, -6.4, -1.0], ['gran', 4.6, 5.8, -.9], ['post', -7.2, 7.6, 1.3], ['chef', 8.6, -7.6, 0], ['balloon', .6, 4.6, -1.1], ['jogger', 6.4, 2.4, -2.4],
        ['man', -7.2, -5.6, 1.2, {'n': 'c5'}], ['man', 3.0, -7.2, -.9, {'n': 'doc'}], ['man', -9.5, 3.0, 1.6, {'n': 'c13'}], ['man', 7.6, 7.4, -1.5, {'n': 'c8'}], ['man', 0.2, -8.2, 0, {'n': 'c3', 'ry': 20}], ['man', 5.4, 12.6, -1.1, {'n': 'c14'}],
        ['man', 9.4, 10.4, 1.7, {'n': 'c15'}], ['man', 7.6, 6.6, 1.5, {'n': 'c10'}], ['man', 11.0, 5.0, 2.0, {'n': 'c6'}], ['man', 8.4, -5.0, 1.4, {'n': 'c11'}], ['man', 12.0, 8.6, 1.9, {'n': 'c0'}]]

STORIES = {
    'ep1': dict(song='myth-of-sisyphus', cue=(DROP,), strikes=STRIKES, count=False, duck=-8.0, read='ep1', day=1,
                mayor=dict(note=['good luck', 'the|comments'], no='Nº 1', law_text='at noon,|everybody|walks|backwards', next='Nº 2'), beats=[
        ('blue', "The mayor *quit*.", [('office', 1, {})], dict(whole=1, hold=.25, sfx=[('whoosh', 0, .25)])),
        ('red', "Did he say *why*?", [('asks', 1, {})], dict(whole=1, hold=.05)),
        ('blue', "It just says, *good luck*.", [('note', 1, {})], dict(hold=.1, sfx=[('whoosh', 0, .3)])),
        ('red', "So who makes the *laws* now?", [('laws', 1, {})], {}),
        ('blue', "Turn it *over*.", [('turn', 1, {})], dict(whole=1, hold=.12)),
        ('red', "The *comments*. Oh *no*.", [('flip', .525, dict(ev=.12)), ('ohno', .475, {})], dict(up=2, pause=.0, hold=.25, sfx=[('whoosh', .0, .5), ('hit', ('end', -.62), .5)])),
        ('blue', "He left one last *law*. At noon, everybody walks *backwards*.", [('lastlaw', .345, {}), ('noon', .655, dict(law='backwards', at='noon', who=NOON))], dict(hold=1.17, sfx=[('whoosh', .05, .4)] + [('tick', 3.0 + .5 * i, .5) for i in range(3)])),
        ('n', "", [], dict(gap=0, until=2.35, mute=1, dip=(-.92, -.03), sfx=[('bell', STRIKES[0], .22), ('whoosh', -.1, .7), ('boom', 0, 1.0), ('blip', .9, .3), ('blip', 1.75, .3)])),
        ('n', "", [('street', .5, dict(law='backwards', cam=[[.4, 7.6, 27.5], [-.8, 7.0, 25.8], [0, 2.9, 3], [-1.0, 2.9, 3], 40],
                                       who=[['band', 11.4, 6.4, 2.1], ['dogwalk', -.2, 8.6, 1.5], ['bus', 3.4, -1.7, 2.4], ['flier', 5.4, 10.4, 2.0, {'z': -2, 's': 1.5}], ['jogger', 7.6, 4.8, -2.4], ['man', -4.0, -6.0, 1.4, {'n': 'c5'}], ['gran', 1.4, -5.8, -1.1]])),
                   ('street', .5, dict(law='backwards', cam=[[-4.0, 4.6, 14.6], [-5.6, 4.3, 13.2], [-5.0, 2.6, -6], [-6.6, 2.7, -6], 44],
                                       who=[['robbery', -3.2, -5.6, 2.4], ['hen', -4.2, .6, -1.5], ['pigeons', -7.6, 2.6, .9, {'n': 3}], ['cone', -1.6, -7.0, -1.2], ['post', -11.6, -7.6, -1.3]]))],
         dict(mute=1, gap=2.35, until=5.35, sfx=[('blip', .4, .25), ('bark', .7, .5), ('ding', 1.9, .4)])),
        ('red', "How do we *fix* this?", [('street', 1, dict(law='backwards', cam=[[.7, 3.2, 19.2], [.2, 3.1, 18.0], [.2, 2.2, 6], [0, 2.2, 6], 42],
                                       who=[['red', 2.7, 7.4, 2.4], ['band', 6.0, -1.0, 1.7], ['dogwalk', -5.4, 1.6, 1.6], ['man', -3.4, -5.6, -1.3, {'n': 'c14'}], ['robbery', 5.0, -5.8, 1.9], ['balloon', 4.6, 2.6, -1.4]]))], dict(whole=1, hold=.05, sfx=[('whoosh', 0, .4)])),
        ('blue', "We need a new *law*.", [('street', 1, dict(law='backwards', cam=[[.2, 3.1, 18.0], [-.2, 3.0, 16.2], [0, 2.2, 6], [.1, 2.2, 6], 42],
                                       who=[['blue', -2.0, 7.4, -1.05], ['red', -1.0, 3.6, 1.8], ['band', 3.4, -1.0, 1.7], ['dogwalk', -7.4, 1.6, 1.6], ['man', -1.6, -5.6, -1.3, {'n': 'c14'}], ['robbery', 2.2, -5.8, 1.9], ['balloon', 6.6, 2.6, -1.4]]))], dict(whole=1, hold=.25)),
        ('n', "", [('stamp', 1, dict(ev=.95))], dict(mute=1, hold=3.3, card=['TOP COMMENT', '*IS THE LAW', 'TOMORROW'], sfx=[('thud', .95, 1.2), ('hit', .95, .5)])),
    ]),
    # A pattern for the days after: copy it, change the law, the comment and the lines. `draft` days are never drawn at night
    'example': dict(draft=True, song='myth-of-sisyphus', cue=(DROP,), strikes=STRIKES, count=False, duck=-8.0, day=2,
                    mayor=dict(no='Nº 2', law_text='gravity|is|optional', next='Nº 3'), beats=[
        ('blue', "Your new law is *in*.", [('lastlaw', 1, {'by': 'blue'})], dict(whole=1)),
        ('red', "Gravity is *optional*?", [('asks', 1, {})], dict(whole=1)),
        ('blue', "It starts at *noon*.", [('noon', 1, dict(law='float', at='noon', who=NOON))], dict(whole=1, hold=1.2)),
        ('n', "", [], dict(gap=0, until=2.6, mute=1, dip=(-.92, -.03), sfx=[('bell', STRIKES[0], .22), ('boom', 0, .8)])),
        ('n', "", [('street', .5, dict(law='float', who=[['bus', 1, -1.7, 1.5], ['dogwalk', -3, 6, 1.5], ['gran', 3, 7, -1]])),
                   ('street', .5, dict(law='float', cam=[[-4, 5, 16], [-5, 6, 15], [-5, 5, -4], [-5.4, 6, -4], 46], who=[['robbery', -4, -5.6, 2], ['hen', -5, .6, -1], ['cone', -6.6, 2.4, .8], ['band', -2, 4.4, 1]]))], dict(mute=1, gap=2.6, until=7.4)),
        ('red', "How do I get *down*?", [('street', 1, dict(law='float', cam=[[0, 5, 17], [0, 8, 16], [0, 5, 4], [0, 9, 4], 48], who=[['red', 0, 5, 0, {'k': 4}], ['blue', -2.2, 6, 0, {'law': 'none'}], ['balloon', 3.4, 2, .6]]))], dict(whole=1)),
        ('blue', "That is a different *law*.", [('street', 1, dict(law='float', cam=[[-1, 2.9, 14], [-1.4, 2.9, 13], [-1.6, 2.6, 6], [-1.6, 2.6, 6], 40], who=[['blue', -2.2, 6, 0, {'law': 'none'}], ['pigeons', 2, 4, .4, {'n': 4}], ['bus', 3, -1.7, 1]]))], dict(whole=1, hold=.4)),
        ('n', "", [('stamp', 1, dict(ev=.95))], dict(mute=1, hold=3.3, card=['TOP COMMENT', '*IS THE LAW', 'TOMORROW'], sfx=[('thud', .95, 1.2)])),
    ]),
}
