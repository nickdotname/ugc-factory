"""what.if.town's stories, second bank (2026-12-21; Dylan: plots held to a "ridiculous high standard", more scenes and
more happening). studio/blox_video.py reads STORIES from here on top of its own.

What every one of these has to pass before it goes in:
  1. a premise you'd repeat to a friend in one breath ("in this town the floor is lava if someone yells it")
  2. somebody ELSE pays for the rule first, and it is funny or it stings
  3. it escalates in pictures: what the narrator says happened is on screen (props, places, people), never told over two
     people standing in a street
  4. a turn: the person we trusted, or the rule, is not what we thought
  5. an ending that re-reads the start: something planted in the first ten seconds is the answer
Two brothers in all of them, but not the same story each time: half are jokes, some are eerie, some tender. No more
"he secretly did it for me" (words, chalk and dream already do that).

Shots: blox_video.S(set, cam, ...). cam is a name or dict(f=[from], t=[at], f2/t2=[where it moves to], push, fov). pos / go /
props are in the set's metres (story.html, drawProps)."""


def S(set_, cam, **kw): return dict(set=set_, cam=cam, **kw)


def P(p, at=(0, 0, 0), **kw): return dict(p=p, at=list(at), **kw)


def C(f, t, **kw): return dict(f=list(f), t=list(t), **kw)


# the street further down, with nothing standing in the way: characters at z about -14
ROAD = C((0, 3.2, 2), (0, 2.0, -14))
ROOF = C((2, 9.5, 4), (-9, 6.8, -9), fov=38)

STORIES = {
    # comedy. Plant: three beds. Turn: what was lost is a person. Last line re-reads every "nope".
    'lost': dict(counter=None, beats=[
        ('n', "In this town, everything you lose ends up at the *lost and found*.",
         [S('shop', 'board', who=['blue'], card='LOST + FOUND'), S('shop', C((3.5, 3.4, 9), (0, 2.6, -3)), who=['red', 'blue'], pos={'red': [-2.2, 3.4, 170]}, moods={'blue': 'blank'})], {'sfx': [('ding', .1)]}),
        ('n', "The catch is, you *forget* you ever had it.", [S('shop', C((-5, 4.4, 1.5), (-1, 4.6, -4.4), f2=(4, 4.4, 1.5), t2=(2, 4.6, -4.4)), who=[])], {}),
        ('n', "Mrs. Kim came in about an umbrella. She left with a *husband*.",
         [S('shop', 'two', who=['kim', 'blue'], pos={'kim': [-1.6, 3.2, 150]}, props=[P('umbrella', (1.2, 2.6, .4), ry=20)], acts={'blue': 'point'}, moods={'blue': 'blank'}),
          S('town', C((0, 2.9, 11), (0, 2.1, 3)), who=['kim', 'mail'], pos={'kim': [-.95, 4, 10], 'mail': [.95, 4, -10]}, acts={'mail': 'wave'}, moods={'kim': 'shock', 'mail': 'grin'})], {'sfx': [('ding', 1.9)]}),
        ('n', "My brother Blue works the counter. Every day I ask if there's anything for *me*.",
         [S('shop', C((2.2, 3.6, 10), (-.1, 2.4, .2)), pos={'red': [-1.5, 2.6, 160]}, acts={'red': 'talk'}, moods={'blue': 'blank'}), S('shop', C((-3.6, 3.1, 7), (.4, 2.4, .2)), pos={'red': [-1.2, 2.6, 160]}, acts={'red': 'shrug'}, moods={'blue': 'blank'})], {}),
        ('blue', "*Nope*.", [S('shop', C((1.0, 3.0, 4.6), (1.2, 2.5, -1.6)), who=['blue'], moods={'blue': 'blank'})], {}),
        ('n', "Then we go home. Just us two. To our room with *three beds*.",
         [S('town', 'wide', who=['red', 'blue'], acts={'red': 'walk', 'blue': 'walk'}, go={'red': [-.9, 9], 'blue': [.9, 9]}),
          S('bedroom', C((9.5, 9.5, 11), (1.7, .6, -1.2), fov=50), night=True, who=[], props=[P('bed', (1.6, 0, -2.2), c='#d9857a'), P('bed', (5.4, 0, -2.2), c='#7fc48a')])], {}),
        ('n', "Never really *thought* about it.", [S('bedroom', C((3.0, 3.4, 11.5), (.6, 2.2, 1.2)), night=True, who=['red', 'blue'], moods={'red': 'blank', 'blue': 'blank'}, props=[P('bed', (1.6, 0, -2.2), c='#d9857a'), P('bed', (5.4, 0, -2.2), c='#7fc48a')])], {}),
        ('n', "Today Blue was out sick. So I went *behind* the counter.",
         [S('shop', C((4.8, 3.6, 6), (0, 2.2, -1)), who=['red'], pos={'red': [-5.6, 2.4, 120]}, go={'red': [-3.2, -1.8]}, acts={'red': 'walk'}), S('shop', C((5, 3, -.4), (-3, 3.2, -4)), who=['red'], pos={'red': [-1.2, -2.0, 100]}, acts={'red': 'look'}, moods={'red': 'worried'})], {}),
        ('n', "There's a shelf with *my name* on it.", [S('shop', C((0, 5.0, 3.6), (0, 5.0, -4)), who=[], props=[P('sign', (0, 4.75, -3.55), text='RED', w=2.4, h=.8)])], {'sfx': [('tick', .9)]}),
        ('n', "And sitting on the shelf, swinging his *legs*...", [S('shop', C((2.4, 4.0, 2.8), (0, 4.4, -3.4)), who=['green'], pos={'green': [0, -3.1, 0, 3.0]}, acts={'green': 'sit'}, moods={'green': 'blank'}, props=[P('sign', (0, 3.2, -3.4), text='RED', w=2.4, h=.8)])], {}),
        ('green', "Took you guys long *enough*.", [S('shop', C((-.4, 5.4, .8), (0, 5.15, -3.1)), who=['green'], pos={'green': [0, -3.1, 0, 3.0]}, acts={'green': 'sit'}, moods={'green': 'blank'})], {'sfx': [('thud', 1.4)]}),
        ('blue', "He kept saying he was our brother. I thought it was a *bit*.",
         [S('kitchen', C((.2, 5.0, 9.4), (0, 1.8, -.3), fov=58), who=['red', 'blue', 'green'], pos={'red': [-2.1, -1, 10], 'green': [0, -1.2, 0], 'blue': [2.1, -1, -10]}, moods={'red': 'shock', 'green': 'mad'}, props=[P('bowl', (-1.6, 1.56, 1.2), s=.7), P('bowl', (0, 1.56, 1.2), s=.7), P('bowl', (1.6, 1.56, 1.2), s=.7)]),
          S('kitchen', 'close', who=['blue', 'green'], focusOn='blue', pos={'blue': [1.6, -1, -6], 'green': [-.7, -1.2, 20]}, moods={'green': 'mad'})], {}),
    ]),
    # comedy, all in the counter: three, two, one, none, and then somebody asks one more question
    'no': dict(counter="NO'S LEFT", beats=[
        ('n', "In this town, you can only say no *three times* in your life.",
         [S('town', 'wide', extras=6, crowdmood='worried', moods={'red': 'worried'}, acts={'red': 'look'}), S('town', 'board', who=[], card='3 NO\'S|PER PERSON')], {'n': 3}),
        ('n', "I used the first one on *broccoli*.", [S('kitchen', C((.6, 4.4, 7.4), (0, 1.8, -.2)), who=['red'], pos={'red': [0, -1.1, 0]}, sz={'red': .9}, acts={'red': 'point'}, moods={'red': 'mad'}, props=[P('bowl', (.75, 1.56, 1.2), s=.8)])], {'n': 2, 'sfx': [('error', 1.3)]}),
        ('n', "The second one on a *nap*.", [S('bedroom', 'bed', who=['red'], acts={'red': 'sleep'}, moods={'red': 'mad'}, sz={'red': .8})], {'n': 1, 'sfx': [('error', .9)]}),
        ('n', "So I have *one* left. And everybody knows it.", [S('town', C((-6, 4.4, 12), (0, 1.8, -3)), who=['red'], pos={'red': [-1.6, 5, 150]}, extras=8, crowdat=[0, -3], line=1.6, moods={'red': 'worried'}, crowdmood='grin')], {}),
        ('blue', "Can I have your *bike*? And your room?", [S('town', 'close', who=['blue'], focusOn='blue', moods={'blue': 'grin'})], {}),
        ('red', "...*yes*.", [S('town', 'close', who=['red'], moods={'red': 'blank'})], {}),
        ('n', "I've been mayor twice. I adopted *nine dogs*.",
         [S('town', 'low', who=['red', 'mayor'], pos={'red': [0, 4, 0], 'mayor': [2.2, 2.6, -20]}, focusOn='red', moods={'red': 'blank', 'mayor': 'grin'}, acts={'mayor': 'cheer'}),
          S('town', C((3, 3.6, 13), (0, 1.0, 1)), who=['red'], pos={'red': [0, 2, 0]}, moods={'red': 'blank'}, props=[P('dog', (x, 0, z), ry=r) for x, z, r in ((-3, 4, -30), (2.4, 4.4, -120), (-1.6, 5.6, -70), (.8, 6.2, -100), (3.6, 2, 170), (-3.8, 1.4, 0), (-2.2, -.6, -50), (2, -.8, -130), (4.4, 5.2, 150))])], {'sfx': [('bark', 1.5), ('bark', 1.9), ('bark', 2.1)]}),
        ('n', "I was saving the last one. For something that *mattered*.", [S('hill', C((3, 2.4, 9.5), (0, 2.0, 0), push=.9), who=['red'], pos={'red': [0, 1.2, 10]}, moods={'red': 'blank'})], {}),
        ('n', "Last night, two men in suits came to the *door*.", [S('town', C((0, 2.6, 13), (0, 2.0, 0)), night=True, who=['suit', 'suit2'], pos={'suit': [-1.1, 1, 0], 'suit2': [1.1, 1, 0]}, go={'suit': [-1.1, 4.4], 'suit2': [1.1, 4.4]}, acts={'suit': 'walk', 'suit2': 'walk'}, moods={'suit': 'blank', 'suit2': 'blank'})], {'sfx': [('thud', 1.2), ('thud', 1.5), ('thud', 1.8)]}),
        ('suit', "We're here to take your *brother*.", [S('town', C((.1, 1.5, 9.4), (.15, 2.5, 3)), night=True, who=['suit', 'suit2'], pos={'suit': [-.9, 3.6, 6], 'suit2': [1.2, 2.8, -6]}, moods={'suit2': 'blank'})], {}),
        ('red', "*No*.", [S('town', 'eyes', night=True, who=['red'], moods={'red': 'mad'}, fx='hit')], {'n': 0, 'sfx': [('boom', .05)]}),
        ('n', "The whole street went *quiet*.", [S('town', 'wide', night=True, extras=8, who=['red'], crowdmood='shock', moods={'red': 'mad'})], {}),
        ('suit', "...to *Hawaii*. He won a trip.", [S('town', C((.15, 2.6, 9.6), (.15, 2.2, 3)), night=True, who=['suit', 'suit2'], pos={'suit': [-.9, 3.6, 6], 'suit2': [1.2, 2.8, -6]}, moods={'suit2': 'sad'}, props=[P('sign', (.15, 1.25, 4.6), text='HAWAII|FOR TWO', w=2.0, h=1.1)]), S('beach', 'wide', who=[], props=[P('plane', (-9, 5.2, -20), to=(9, 7.6, -22), ease='lin', s=1.2)])], {}),
        ('blue', "Can I *yell* at you?", [S('town', 'close', night=True, who=['blue'], focusOn='blue', moods={'blue': 'mad'})], {}),
        ('red', "...*yes*.", [S('town', 'two', night=True, moods={'red': 'blank', 'blue': 'mad'})], {}),
    ]),
    # eerie. Plant: "I'm always tired by nine". Turn: why the minute exists. Ending: the one who winds everybody
    'nine': dict(counter=None, beats=[
        ('n', "In this town, everyone closes their eyes at *nine*. For one minute.",
         [S('town', C((1.5, 4.6, 17), (0, 2.6, -2)), night=True, extras=8, crowdmood='closed', moods={'red': 'closed', 'blue': 'closed'}, props=[P('clock', (0, 7.4, -2), hour=9, s=1.1)])], {'sfx': [('bell', .1), ('bell', 1.5)]}),
        ('n', "It's the law. Nobody knows *why*.", [S('town', 'board', night=True, who=[], card='9:00 PM|EYES SHUT')], {}),
        ('n', "I'm always so *tired* by nine, I never cared.", [S('town', 'close', night=True, who=['red'], acts={'red': 'down'}, moods={'red': 'closed'})], {}),
        ('n', "Last night, I *peeked*.", [S('town', 'eyes', night=True, who=['red'], moods={'red': ['closed', 'shock']})], {'sfx': [('tick', .9)]}),
        ('n', "Everyone on the street had *stopped*. Not standing still. Stopped.",
         [S('town', C((-4, 2.2, 6), (0, 1.8, -5), f2=(3, 2.2, 5), t2=(0, 1.8, -6)), night=True, who=[], extras=8, crowdact='still', crowdmood='closed'), S('town', C((1.6, 2.9, 3.4), (0, 2.4, -1)), night=True, who=['kim'], pos={'kim': [0, -1, 20]}, acts={'kim': 'still'}, moods={'kim': 'closed'})], {}),
        ('n', "And down the middle came my brother Blue. With a big gold *key*.",
         [S('town', C((0, 1.3, 9), (0, 2.2, -8)), night=True, who=['blue'], pos={'blue': [0, -16, 0]}, go={'blue': [0, -3]}, acts={'blue': 'walk'}, moods={'blue': 'blank'}, extras=6, crowdat=[0, -9], line=2.6, crowdact='still', crowdmood='closed', props=[P('key', (.9, 1.0, .5), on='blue', s=1.1)])], {'sfx': [('tick', .3), ('tick', .9), ('tick', 1.5), ('tick', 2.1)]}),
        ('n', "He put it in Mrs. Kim's back. And he *wound* her.", [S('town', C((3.4, 2.7, 6.5), (0, 1.7, 1)), night=True, who=['kim', 'blue'], pos={'kim': [-.7, 0, 200], 'blue': [1.2, 1.6, -130]}, acts={'kim': 'still', 'blue': 'hold'}, moods={'kim': 'closed', 'blue': 'blank'}, props=[P('key', (0, 1.75, -.3), on='kim', wind=4)])], {'sfx': [('wind', 1.3), ('wind', 2.1)]}),
        ('n', "Then the mailman. Then the *mayor*. Then he got to me.",
         [S('town', C((3, 2.7, 6.5), (0, 1.7, 1)), night=True, who=['mail', 'blue'], pos={'mail': [-.7, 0, 200], 'blue': [1.2, 1.6, -130]}, acts={'mail': 'still', 'blue': 'hold'}, moods={'blue': 'blank'}, props=[P('key', (0, 1.75, -.3), on='mail', wind=4)]),
          S('town', C((-3, 2.7, 6.5), (0, 1.7, 1)), night=True, who=['mayor', 'blue'], pos={'mayor': [-.7, 0, 165], 'blue': [1.4, 1.6, -130]}, acts={'mayor': 'still', 'blue': 'hold'}, moods={'blue': 'blank'}, props=[P('key', (0, 1.75, -.3), on='mayor', wind=4)])], {'sfx': [('wind', .4), ('wind', 1.6)]}),
        ('blue', "You're running *slow* this week. I was worried.", [S('town', C((-2.2, 2.9, 9.6), (.4, 2.2, 3.4)), night=True, pos={'red': [-.5, 4.4, 0], 'blue': [1.1, 2.9, -30]}, moods={'red': 'shock'}, acts={'red': 'still'}, props=[P('key', (0, 1.75, -.3), on='red', wind=3)])], {'sfx': [('wind', .5)]}),
        ('red', "Who winds *you*?", [S('town', 'close2', night=True, who=['red'], moods={'red': 'worried'})], {}),
        ('n', "He turned *around*.", [S('town', C((.2, 2.7, 8.6), (.9, 1.9, 4)), night=True, who=['blue'], pos={'blue': [.9, 4, 195]}, acts={'blue': 'down'}, props=[P('key', (0, 1.75, -.3), on='blue', wind=.35)])], {'sfx': [('tick', .4), ('tick', 1.3)]}),
        ('blue', "I was hoping one of you would *peek*.", [S('town', 'close', night=True, who=['blue'], focusOn='blue', acts={'blue': 'down'}, moods={'blue': 'smile'})], {}),
    ]),
    # tender, with a joke in it. Plant: "against me, he has never lost"
    'rps': dict(counter="BLUE'S WINNING STREAK", beats=[
        ('n', "In this town, rock paper scissors is the *law*. Loser has to do it.",
         [S('town', C((0, 3.2, 15.5), (0, 2.6, 2)), who=[], extras=5, crowdmood='shock', props=[P('hand', (-1.7, 2.6, 4), kind='rock', sleeve='#2f86e0', c='#eac39a', rz=-14, ry=20), P('hand', (1.7, 2.6, 4), kind='scissors', rz=14, ry=-20)]), S('town', 'board', who=[], card='LOSER|DOES IT')], {'n': 3650, 'sfx': [('thud', .3), ('thud', .7), ('thud', 1.1)]}),
        ('n', "That's how we got a mayor. That's how we got a *dentist*.", [S('town', 'close', who=['mayor'], focusOn='mayor', pos={'mayor': [-.95, 4, 10]}, moods={'mayor': 'sad'}), S('town', 'close', who=['mail'], focusOn='mail', pos={'mail': [-.95, 4, 10]}, moods={'mail': 'shock'})], {}),
        ('n', "Against me, my brother Blue has *never* lost. Ten years.", [S('town', 'two', acts={'blue': 'cheer', 'red': 'down'}, moods={'blue': 'grin', 'red': 'blank'})], {'n': 3651, 'sfx': [('win', 1.6)]}),
        ('n', "I do the dishes. I had a root canal. *His* root canal.", [S('kitchen', C((-2.6, 3.4, 2.4), (.8, 2.2, -4)), who=['red'], pos={'red': [.4, -2.9, 160]}, acts={'red': 'type'}, moods={'red': 'blank'}), S('town', 'close', who=['red'], moods={'red': 'closed'}, props=[P('umbrella', (0, 9, 0))])], {'n': 3652}),
        ('n', "Then the *volcano* woke up. Somebody had to go turn it off.",
         [S('town', C((0, 3, 16), (0, 8, -40)), extras=6, crowdact='run', crowdmood='shock', who=[], fx='shake', props=[P('volcano', (0, -2, -92))]), S('town', C((4, 2.2, 10), (0, 6, -30)), fx='shake', moods={'red': 'shock', 'blue': 'shock'}, pos={'red': [-1, 4, 160], 'blue': [1, 4, 190]}, props=[P('volcano', (0, -2, -92))])], {'sfx': [('boom', .2), ('boom', 1.8)]}),
        ('n', "The whole town played. It came down to *us*.", [S('town', C((9, 3.6, 7), (0, 1.8, 2)), pos={'red': [-2, 2, 90], 'blue': [2, 2, -90]}, acts={'red': 'hold', 'blue': 'hold'}, moods={'red': 'worried', 'blue': 'blank'}, extras=8, crowdat=[0, -4], line=1.5, crowdmood='worried')], {}),
        ('n', "Here's the thing. Blue only throws *rock*. I've known since I was six.", [S('town', 'close', who=['blue'], focusOn='blue', moods={'blue': 'blank'}), S('town', 'close', who=['red'], moods={'red': 'worried'})], {}),
        ('n', "So I threw scissors. Like *always*.", [S('town', C((0, 3.0, 14.5), (0, 2.8, 4)), who=[], props=[P('hand', (1.7, -.5, 4), to=(1.4, 2.7, 4), kind='scissors', rz=10, ry=-15, ease='smooth')])], {'sfx': [('whoosh', .5)]}),
        ('n', "He threw *paper*.", [S('town', C((0, 3.0, 14.5), (0, 2.8, 4)), who=[], fx='hit', hitat=.4, props=[P('hand', (1.4, 2.7, 4), kind='scissors', rz=10, ry=-15), P('hand', (-4, 5.5, 4), to=(-1.6, 2.6, 4), kind='paper', sleeve='#2f86e0', c='#eac39a', rz=-8, ry=15, ease='drop', land=.4)])], {'n': 0, 'sfx': [('boom', .35)]}),
        ('red', "You always throw *rock*.", [S('town', 'close2', who=['red'], moods={'red': 'shock'})], {}),
        ('blue', "You always let me *win*.", [S('town', 'close', who=['blue'], focusOn='blue', moods={'blue': 'smile'})], {}),
        ('n', "So he has to go. The law doesn't say he goes *alone*.", [S('town', C((0, 2.6, 6), (0, 6.5, -40)), pos={'red': [3.2, -1, 180], 'blue': [-.9, -6, 180]}, go={'red': [.9, -16], 'blue': [-.9, -17]}, acts={'red': 'run', 'blue': 'walk'}, props=[P('volcano', (0, -2, -92))])], {'sfx': [('boom', 1.0)]}),
        ('blue', "Best of *three*?", [S('town', C((0, 2.8, 4), (0, 6, -40)), pos={'red': [.9, -12, 180], 'blue': [-.9, -12, 180]}, go={'red': [.9, -20], 'blue': [-.9, -20]}, acts={'red': 'walk', 'blue': 'walk'}, props=[P('volcano', (0, -2, -92))])], {}),
    ]),
    # pure joke. The counter IS the plant: it says COUCHES SOLD from the first frame and nobody explains it
    'lava': dict(counter='COUCHES SOLD', beats=[
        ('n', "In this town, when somebody yells the floor is *lava*, it's lava.",
         [S('town', C((2, 5, 15), (0, 1.8, 1)), who=['red'], pos={'red': [0, 3, 0, 1.45]}, acts={'red': 'cheer'}, moods={'red': 'shock'}, props=[P('lava', (0, .12, 0)), P('couch', (0, 0, 2.8)), P('couch', (-4.6, 0, -4), c='#4f8fd0', ry=20), P('car', (4.6, -.5, -5), ry=70)], extras=1, crowdat=[-4.6, -4, 1.45], crowdact='fall', crowdmood='shock')], {'n': 3, 'sfx': [('siren', .1), ('rain', .5)]}),
        ('n', "You get five seconds. Nobody knows *who* yells it.", [S('town', 'wide', who=[], extras=8, crowdact='run', crowdmood='shock', fx='shake'), S('town', 'board', who=[], card='WHO KEEPS|YELLING')], {'n': 12, 'sfx': [('siren', .2)]}),
        ('n', "It happened at *school*.", [S('classroom', C((6, 6, 10), (0, 1.8, -2.4)), who=[], extras=6, crowdat=[0, -2.2, 1.6], line=2.0, crowdact='cheer', crowdmood='shock', props=[P('lava', (0, .12, 0)), P('couch', (-3.2, 0, -2)), P('couch', (3.2, 0, -2), c='#7ab86a')])], {'n': 41}),
        ('n', "It happened at a *wedding*.", [S('hill', C((0, 3.6, 12), (0, 2.6, 0)), who=['kim', 'mail', 'mayor'], pos={'kim': [-1.0, .6, 15, 1.45], 'mail': [1.0, .6, -15, 1.45], 'mayor': [0, -.7, 0, 2.6]}, moods={'kim': 'shock', 'mail': 'shock', 'mayor': 'blank'}, props=[P('lava', (0, .3, 0)), P('couch', (0, 0, .4), c='#f4f1ea')])], {'n': 160}),
        ('n', "Grandpa hasn't touched the ground since *March*.", [S('kitchen', C((2, 5.6, 5), (-4.2, 6.2, -4.6)), who=['mayor'], pos={'mayor': [-4.4, -4.4, 20, 4.85]}, acts={'mayor': 'sit'}, moods={'mayor': 'blank'})], {}),
        ('n', "So everyone keeps a couch *close*. Every yard. Every sidewalk.", [S('town', C((7, 9, 17), (0, .5, -6), f2=(-3, 9, 14)), who=[], props=[P('couch', (x, 0, z), c=c, ry=r) for x, z, c, r in ((-2.2, 6, '#c8584a', 15), (2, 3, '#4f8fd0', -20), (-1.8, -1, '#e8c24a', 10), (2.2, -5, '#7ab86a', -8), (-2.2, -9, '#b57ad0', 20), (1.8, -13, '#e07a3a', -15), (-2, -17, '#4f8fd0', 5), (2.2, -21, '#c8584a', -10))])], {'n': 900, 'sfx': [('thud', .4), ('thud', .9), ('thud', 1.4), ('thud', 1.9)]}),
        ('n', "My brother Blue sells *couches*.", [S('shop', C((1.5, 4.2, 14), (0, 3.4, -2)), who=['blue'], pos={'blue': [0, 3.2, 0]}, acts={'blue': 'wave'}, moods={'blue': 'grin'}, card="BLUE'S COUCHES", props=[P('couch', (-3.8, 0, 3.4), ry=18), P('couch', (3.8, 0, 3.4), c='#4f8fd0', ry=-18)])], {'n': 2400, 'sfx': [('ding', .9)]}),
        ('n', "Last night, I heard someone on the *roof*.", [S('bedroom', 'bed', night=True, who=['red'], acts={'red': 'sleep'}, moods={'red': 'shock'})], {'sfx': [('thud', .8), ('thud', 1.3)]}),
        ('blue', "The floor is *lava*!", [S('town', C((-2, 6.4, 6), (-9.8, 8.4, -6.4)), night=True, who=['blue'], pos={'blue': [-10, -6.2, 45, 6.6]}, acts={'blue': 'cheer'}, moods={'blue': 'grin'})], {'sfx': [('siren', .5)]}),
        ('n', "We looked at each other for a *long* time.", [S('town', C((-3.6, 5.6, 4.4), (-9.8, 8.0, -6.4)), night=True, who=['blue'], pos={'blue': [-10, -6.2, 45, 6.6]}, acts={'blue': 'still'}, moods={'blue': 'shock'}), S('town', C((-7, 6, -2), (-4.6, 2.6, 4)), night=True, who=['red'], pos={'red': [-4.6, 4, 215]}, acts={'red': 'lookup'}, moods={'red': 'blank'}, props=[P('lava', (0, .12, 0)), P('couch', (-4.6, -1.3, 4), ry=215)])], {'n': 4000}),
        ('blue', "I can do you a free *footstool*.", [S('town', C((-4.6, 7.4, -.6), (-9.8, 8.8, -6.4)), night=True, who=['blue'], pos={'blue': [-10, -6.2, 45, 6.6]}, moods={'blue': 'smile'})], {}),
    ]),
    # thriller that turns out to be a joke, and then a threat. Everything he did in the hour comes due
    'mirror': dict(counter='MINUTES LEFT', beats=[
        ('n', "In this town, your mirror is one hour *ahead*.", [S('mirror', C((1.2, 3.3, 10.6), (0, 2.5, -1)), who=['red', 'twin'], pos={'red': [-.7, 3.4, 180], 'twin': [.5, -2.6, 0]}, acts={'red': 'still', 'twin': 'wave'}, moods={'twin': 'grin'})], {}),
        ('n', "Spinach. Bad hair. You see it *coming*. You just can't stop it.", [S('mirror', C((.3, 2.9, 5), (0, 2.5, -2)), who=['twin'], pos={'twin': [0, -2.2, 0]}, moods={'twin': 'worried'})], {}),
        ('n', "My brother Blue saw a broken bed. So he slept on the *floor*. It fell on him.",
         [S('bedroom', C((6.8, 6.6, 9.4), (1.6, .3, 1.6)), night=True, who=['blue'], pos={'blue': [1.8, 2.6, 0, .35]}, acts={'blue': 'sleep'}, moods={'blue': 'closed'}), S('bedroom', C((7, 6, 9), (1.8, .8, 1)), night=True, who=['blue'], pos={'blue': [1.8, 2.6, 0, .35]}, acts={'blue': 'sleep'}, moods={'blue': 'shock'}, fx='hit', hitat=.45, props=[P('bed', (1.8, 7, .4), to=(1.8, .35, .4), ease='drop', land=.45)])], {'sfx': [('crash', 3.3)]}),
        ('n', "This morning I looked in the mirror. And nobody was *there*.",
         [S('mirror', C((1.4, 3.3, 10.6), (0, 2.5, -1)), who=['red'], pos={'red': [-.8, 3.4, 180]}, acts={'red': 'look'}), S('mirror', C((0, 3.0, 7), (0, 2.9, -3), push=1.6), who=[])], {'n': 60, 'sfx': [('boom', 2.4)]}),
        ('n', "I had one *hour*.", [S('town', 'eyes', who=['red'], moods={'red': 'shock'})], {'n': 59, 'sfx': [('tick', .1), ('tick', .6), ('tick', 1.1)]}),
        ('n', "I gave Blue my dog. I told him he's my best *friend*.", [S('town', C((0, 3, 12), (0, 1.8, 3.6)), acts={'red': 'hug', 'blue': 'still'}, pos={'red': [-.62, 4, 78], 'blue': [.62, 4, -70]}, moods={'red': 'sad', 'blue': 'shock'}, props=[P('dog', (.1, 0, 6), ry=-70, s=.85)])], {'n': 31, 'sfx': [('bark', 1.0)]}),
        ('n', "I told him who broke his *guitar*.", [S('town', C((.2, 2.6, 10.4), (.2, 1.6, 4)), who=['red'], pos={'red': [-.6, 4, 12]}, moods={'red': 'sad'}, acts={'red': 'down'}, props=[P('guitar', (1.15, .1, 5), broken=1, s=.95, rz=8)])], {'n': 12}),
        ('n', "One minute left. And Blue goes, let's get *pizza*.", [S('town', C((2, 2.4, 11), (0, 2, 2)), pos={'red': [-.9, 3, 0], 'blue': [.9, 3.6, 0]}, go={'red': [-.9, 7], 'blue': [.9, 7.6]}, acts={'red': 'run', 'blue': 'run'}, moods={'red': 'shock', 'blue': 'grin'})], {'n': 1, 'sfx': [('tick', .2), ('tick', .7), ('tick', 1.2), ('tick', 1.7)]}),
        ('n', "Oh. The bathroom was empty. Because I was at *pizza*.",
         [S('mirror', C((0, 3.0, 9), (0, 2.9, -2)), who=[]), S('kitchen', C((0, 3.8, 7.6), (0, 2.0, 0)), moods={'red': 'grin', 'blue': 'blank'}, props=[P('pizza', (0, 1.56, 1.1), s=1.1)])], {'n': 0, 'sfx': [('ding', .4)]}),
        ('blue', "So. Who broke my *what*?", [S('kitchen', 'close', who=['blue'], focusOn='blue', moods={'blue': 'mad'})], {}),
        ('n', "I looked at the mirror on the wall. In one hour, I'm wearing a *cast*.", [S('kitchen', 'close', who=['red'], moods={'red': 'shock'}), S('mirror', C((.2, 3, 6), (0, 2.6, -2)), who=['twin', 'twinb'], pos={'twin': [-.7, -2.4, 8], 'twinb': [1.1, -3.4, -10]}, acts={'twin': 'still'}, moods={'twin': 'sad', 'twinb': 'grin'}, props=[P('cast', (.82, .95, 0), on='twin')])], {'sfx': [('thud', 2.8)]}),
    ]),
    # tender and strange: the string. "Nothing." said twice, by two people, meaning two different things
    'heavy': dict(counter=None, beats=[
        ('n', "In this town, secrets are *heavy*. The mayor fell through his own floor.",
         [S('town', C((1.4, 2.8, 9.5), (0, 1.9, 2)), who=['mayor', 'kim'], pos={'mayor': [0, 3, 0], 'kim': [2.2, .6, -20]}, moods={'mayor': 'worried', 'kim': 'shock'}, props=[P('cracks', (0, 0, 3))]), S('town', C((2, 4.2, 9), (0, .6, 3)), who=['mayor', 'kim'], pos={'mayor': [0, 3, 0], 'kim': [2.2, .6, -20]}, go={'mayor': [0, 3, -1.9]}, drop=1, acts={'mayor': 'fall'}, moods={'mayor': 'shock', 'kim': 'shock'}, fx='shake', props=[P('cracks', (0, 0, 3), s=1.4)])], {'sfx': [('crack', 1.4), ('crash', 2.4)]}),
        ('n', "I can't keep one. So I *float*.", [S('town', C((0, 1.2, 12), (0, 4.6, 0)), who=['red'], pos={'red': [0, 1, 0, 1.5]}, go={'red': [0, 1, 5]}, acts={'red': 'float'}, moods={'red': 'blank'})], {'sfx': [('whoosh', .6)]}),
        ('n', "My brother Blue holds the *string*. He always has.", [S('town', C((2, 2.6, 14), (0, 3.4, 1)), pos={'red': [-1.4, 1, 10, 4.2], 'blue': [1, 3, -20]}, acts={'red': 'float', 'blue': 'hold'}, props=[P('rope', a='blue', b='red')])], {}),
        ('n', "This year, he started leaving *cracks*.", [S('town', C((2.4, 1.3, 9), (0, .7, 2)), who=['blue'], pos={'blue': [0, -2, 0]}, go={'blue': [0, 3]}, acts={'blue': 'walk'}, moods={'blue': 'blank'}, fx='shake', props=[P('cracks', (0, 0, -1.5)), P('cracks', (.3, 0, .6)), P('cracks', (-.2, 0, 2.8))])], {'sfx': [('crack', .6), ('crack', 1.1), ('crack', 1.6)]}),
        ('n', "He broke the porch. He broke the *bus*.", [S('town', C((2, 3.6, 18), (0, 1.8, 2), fov=52), who=['blue'], pos={'blue': [-1.6, 6.4, 10]}, moods={'blue': 'sad'}, fx='hit', hitat=.3, props=[P('bus', (.6, 0, 2), rz=9)])], {'sfx': [('crash', .9)]}),
        ('red', "What are you *hiding*?", [S('town', C((1.6, 1.4, 6.6), (-.6, 5.6, 1)), who=['red'], pos={'red': [-.6, 1, 20, 4.2]}, acts={'red': 'float'}, moods={'red': 'worried'})], {}),
        ('blue', "*Nothing*.", [S('town', C((1.8, 2.4, 10), (.4, 1.2, 3)), who=['blue'], pos={'blue': [.4, 3, 0]}, go={'blue': [.4, 3, -.75]}, drop=1, moods={'blue': 'sad'}, fx='hit', hitat=.6, props=[P('cracks', (.4, 0, 3), s=1.5)])], {'sfx': [('boom', .5), ('crack', .6)]}),
        ('n', "He went in up to his *knees*.", [S('town', C((3, .8, 8.5), (.4, .8, 3)), who=['blue'], pos={'blue': [.4, 3, 0, -.75]}, acts={'blue': 'down'}, moods={'blue': 'sad'}, props=[P('cracks', (.4, 0, 3), s=1.5)])], {}),
        ('blue', "If I tell you, I get *light*. Then who holds the string?", [S('town', C((-.6, 1.4, 7.2), (.4, 1.7, 3)), who=['blue'], pos={'blue': [.4, 3, 0, -.75]}, acts={'blue': 'lookup'}), S('town', C((0, 1.6, 13), (0, 3.4, 1)), pos={'red': [-1.2, 1, 10, 4.2], 'blue': [.8, 3, -10, -.75]}, acts={'red': 'float', 'blue': 'hold'}, props=[P('rope', a='blue', b='red'), P('cracks', (.8, 0, 3), s=1.5)])], {}),
        ('n', "So that night, I got a secret of my *own*.", [S('town', C((0, 1.4, 12), (0, 2.8, 2)), night=True, who=['red'], pos={'red': [0, 3, 0, 4.2]}, go={'red': [0, 3, 0]}, acts={'red': 'float'}, moods={'red': 'closed'})], {'sfx': [('thud', 2.0)]}),
        ('n', "It's a small one. But I'm *standing*.", [S('town', C((1.6, .7, 8), (0, 1.6, 3)), who=['red'], pos={'red': [0, 3, 0]}, moods={'red': 'grin'}, props=[P('cracks', (0, 0, 3), s=.45)])], {}),
        ('blue', "What is *it*?", [S('town', 'close', who=['blue'], focusOn='blue', moods={'blue': 'shock'})], {}),
        ('red', "*Nothing*.", [S('town', 'close', who=['red'], moods={'red': 'smile'})], {}),
    ]),
    # a race. Turn: the person who was never counted is the one counting
    'hello': dict(counter='NAMES LEFT TO SAY', beats=[
        ('n', "In this town, if nobody says your name for a day, you *disappear*.",
         [S('town', 'wide', extras=7, moods={'red': 'worried'}), S('town', C((0, 3, 9), (0, 2, 0)), who=['mail'], pos={'mail': [0, 1, 0]}, sz={'mail': [1, .02]}, acts={'mail': 'wave'}, moods={'mail': 'shock'})], {'n': 212, 'sfx': [('pop', 3.0)]}),
        ('n', "So every morning my brother Blue says all of them. All two hundred and *twelve*.", [S('town', C((-4, 3, 11), (0, 2, -2), f2=(3, 3, 11)), who=['blue'], pos={'blue': [0, 4, 170]}, acts={'blue': 'wave'}, extras=8, crowdat=[0, -2], line=1.6, crowdact='wave', crowdmood='grin')], {}),
        ('n', "It takes him three hours. It's *embarrassing*.", [S('town', 'close2', who=['red'], acts={'red': 'facepalm'}, moods={'red': 'blank'})], {}),
        ('n', "Yesterday, he lost his *voice*.", [S('bedroom', 'bed', who=['blue'], acts={'blue': 'sleep'}, moods={'blue': 'sad'})], {}),
        ('n', "I know *four* names.", [S('town', 'close', who=['red'], moods={'red': 'shock'})], {'n': 208, 'sfx': [('error', .3)]}),
        ('n', "By noon, half the street was *gone*.", [S('town', C((0, 4, 14), (0, 1.8, -3)), who=[], extras=8, crowdat=[0, -2], line=1.6, crowdmood='shock'), S('town', C((0, 4, 14), (0, 1.8, -3)), who=[], extras=3, crowdat=[0, -2], line=1.6, crowdmood='shock')], {'sfx': [('pop', 1.0), ('pop', 1.2), ('pop', 1.35), ('pop', 1.6)]}),
        ('n', "So I ran. Every house. Every *door*.", [S('town', C((0, 2.4, 6), (0, 2, -16)), who=['red'], pos={'red': [0, -20, 0]}, go={'red': [0, 1]}, acts={'red': 'run'}, moods={'red': 'shock'}, fx='shake')], {'n': 150, 'sfx': [('thud', .3), ('thud', .7), ('thud', 1.1), ('thud', 1.5)]}),
        ('red', "What's your *name*?", [S('town', C((-2.6, 2.7, 9), (.2, 2.1, 3.6)), who=['red', 'kim'], pos={'red': [-.9, 4, 70], 'kim': [1.0, 3.6, -50]}, moods={'kim': 'shock'})], {}),
        ('n', "Nobody had ever *asked* them.", [S('town', 'close', who=['kim'], focusOn='kim', pos={'kim': [-.95, 4, 10]}, moods={'kim': 'smile'})], {'n': 60}),
        ('n', "One minute to midnight. Two hundred and *eleven*. Everyone was back.", [S('town', C((0, 5, 16), (0, 2, -2)), night=True, who=['red'], pos={'red': [0, 5, 170]}, extras=8, crowdat=[0, -2], line=1.6, crowdact='cheer', crowdmood='grin', props=[P('clock', (0, 7.8, -3), hour=11.98)])], {'n': 1, 'sfx': [('bell', 1.2)]}),
        ('n', "And nobody had said *mine*.", [S('town', C((0, 2.8, 9.6), (0, 1.8, 4), push=1.2), night=True, who=['red'], pos={'red': [0, 4, 0]}, sz={'red': [1, .45]}, acts={'red': 'down'}, moods={'red': 'shock'})], {'sfx': [('boom', .4)]}),
        ('blue', "*Red*.", [S('town', C((-2, 2.6, 10), (.4, 1.8, 3)), night=True, pos={'red': [-.7, 4.4, 40], 'blue': [1.4, 2.2, -30]}, sz={'red': [.45, 1]}, moods={'red': 'shock'})], {'n': 0, 'sfx': [('chime', .2)]}),
        ('n', "He'd been *saving* his voice.", [S('town', C((0, 2.9, 11), (0, 1.9, 3.4)), night=True, pos={'red': [-.56, 4, 78], 'blue': [.56, 4, -78]}, acts={'red': 'hug', 'blue': 'hug'}, moods={'red': 'smile', 'blue': 'smile'})], {}),
    ]),
    # joke, then a chill. Plant: the pipes. Everything he wasted the minute on, and what he said with the last second
    'dog': dict(counter='SECONDS LEFT', beats=[
        ('n', "In this town, your dog can *talk*. For one minute a year.",
         [S('town', C((3.2, 1.9, 9), (0, 1.3, 3.6)), who=[], props=[P('dog', (-.4, 0, 3.6), ry=-55, s=1.35, talk=1)]), S('town', 'two', moods={'red': 'grin', 'blue': 'grin'}, acts={'red': 'cheer', 'blue': 'cheer'}, props=[P('dog', (0, 0, 6), ry=-90, talk=1)])], {'n': 60, 'sfx': [('bark', .1), ('bark', .4)]}),
        ('n', "Last year he used it all on the word *squirrel*.", [S('town', C((4, 2, 8), (0, 1.4, 2)), who=['blue'], pos={'blue': [2.4, 1.6, -30]}, moods={'blue': 'sad'}, props=[P('dog', (-.6, 0, 3), ry=-30, s=1.2, talk=1)])], {}),
        ('n', "This year we wrote *questions*. We cooked. We held a meeting.", [S('kitchen', C((2, 4.0, 8), (0, 2, 0)), acts={'red': 'point', 'blue': 'hold'}, props=[P('sign', (0, 4.7, -5.4), text='1. WHAT IS LOVE|2. DO YOU LIKE US|3. WHO ATE THE SHOE', w=5, h=2.4, style='paper'), P('dog', (0, 1.56, 1.1), ry=-90, s=.8)])], {}),
        ('dog', "*Squirrel*.", [S('kitchen', C((2.6, 2.7, 6.2), (0, 2.3, 1.1)), who=[], props=[P('dog', (-.3, 1.56, 1.1), ry=-50, s=1.0, talk=1)])], {'n': 48}),
        ('red', "Biscuit. *Please*.", [S('kitchen', 'close', who=['red'], moods={'red': 'worried'})], {'n': 31}),
        ('dog', "Squirrel. Squirrel. *Squirrel*.", [S('kitchen', C((1.6, 2.6, 5.2), (0, 2.5, 1.1)), who=[], props=[P('dog', (-.3, 1.56, 1.1), ry=-60, s=1.0, talk=1)]), S('kitchen', 'two', acts={'red': 'facepalm', 'blue': 'down'}, moods={'red': 'blank', 'blue': 'sad'}, props=[P('dog', (0, 1.56, 1.1), ry=-90, s=.8, talk=1)])], {'n': 9}),
        ('n', "Three seconds left. He looked at the *ceiling*.", [S('kitchen', C((2.2, 2.4, 5.4), (0, 2.6, 1.1)), who=[], props=[P('dog', (-.3, 1.56, 1.1), ry=-60, rz=24, s=1.0)]), S('kitchen', C((0, 1.6, 3), (0, 9, -3.4)), who=[])], {'n': 3, 'sfx': [('tick', .1), ('tick', .7), ('tick', 1.3)]}),
        ('dog', "Oh. The man in the attic says *hi*.", [S('kitchen', C((1.4, 2.8, 4.6), (0, 2.6, 1.1)), who=[], props=[P('dog', (-.3, 1.56, 1.1), ry=-68, s=1.0, talk=1)])], {'n': 0, 'sfx': [('boom', 1.9)]}),
        ('n', "Blue always said the footsteps were the *pipes*.", [S('kitchen', 'two', acts={'red': 'lookup', 'blue': 'lookup'}, moods={'red': 'shock', 'blue': 'shock'}), S('kitchen', 'close', who=['blue'], focusOn='blue', moods={'blue': 'shock'})], {'sfx': [('thud', .9), ('thud', 1.4), ('thud', 1.9)]}),
        ('n', "He can't tell us anything *else* until next year.",
         [S('town', C((-3, 2.4, 9), (-10, 5.6, -7), fov=40), night=True, who=[], props=[P('attic', (-10, 6.3, -5.4), s=1.05, who=1)]), S('town', C((-6, 5.2, 4), (-10.35, 7.7, -5.4), fov=33, push=1.4), night=True, who=[], props=[P('attic', (-10, 6.3, -5.4), s=1.05, who=1)])], {'sfx': [('bell', 1.6)]}),
    ]),
    # tender, and it does not stop at the brother: the whole street comes down the stairs
    'cloud': dict(counter=None, beats=[
        ('n', "In this town, when you're sad, it rains. Only on *you*.",
         [S('town', C((1.5, 3.6, 13), (0, 2.6, 2)), who=['red'], pos={'red': [0, 3, 0]}, acts={'red': 'down'}, moods={'red': 'sad'}, extras=4, crowdat=[0, -7], line=2.6, props=[P('cloud', (0, 5.0, 0), on='red', s=1.15)])], {'sfx': [('rain', 0), ('rain', 2.0)]}),
        ('n', "And a cloud never goes away. It just *moves* to somebody else.", [S('town', C((0, 3.4, 13), (0, 2.8, 2)), who=['kim', 'mail'], pos={'kim': [-1.9, 2, 10], 'mail': [1.9, 2, -10]}, moods={'kim': ['sad', 'smile'], 'mail': ['smile', 'sad']}, props=[P('cloud', (-1.9, 4.8, 2), to=(1.9, 4.8, 2))])], {'sfx': [('whoosh', 1.6)]}),
        ('n', "I had mine all *spring*. People crossed the street.", [S('town', C((-3, 3, 12), (0, 2.4, 1)), who=['red'], pos={'red': [-1.4, 0, 0]}, go={'red': [-1.4, 5]}, acts={'red': 'walk'}, moods={'red': 'sad'}, extras=3, crowdat=[3.4, 0], line=1.4, crowdmood='worried', props=[P('cloud', (0, 4.6, 0), on='red')])], {'sfx': [('rain', 0)]}),
        ('n', "Then one morning it was *gone*. I ran around like an idiot.", [S('town', C((0, 1.6, 12), (0, 2.6, 2)), who=['red'], pos={'red': [-2.4, 0, 20]}, go={'red': [1.4, 5]}, acts={'red': 'cheer'}, moods={'red': 'grin'})], {'sfx': [('chime', .7)]}),
        ('n', "My brother Blue moved into the *basement*. He said he liked the quiet.", [S('basement', C((6, 6.5, 9), (2, 2.4, -1)), night=True, who=['blue'], pos={'blue': [4.6, 1.8, -60, 1.2]}, go={'blue': [1.8, .6, 0]}, acts={'blue': 'walk'}, props=[P('suitcase', (.62, -.1, .3), on='blue', s=.7)])], {}),
        ('n', "His shoes were always *wet*.", [S('kitchen', C((1.8, .9, 4.6), (1.35, .35, -.9)), who=['blue'], pos={'blue': [1.35, -.4, -8]}, props=[P('puddle', (1.35, 0, .1))])], {'sfx': [('tick', .4), ('tick', .9), ('tick', 1.5)]}),
        ('n', "So I opened the *door*.", [S('basement', C((4.6, 5.2, 3.6), (-.4, 1.8, -.6), push=1), night=True, who=['blue'], pos={'blue': [-.4, -.6, 40]}, acts={'blue': 'sit'}, moods={'blue': 'sad'}, props=[P('cloud', (0, 4.6, 0), on='blue', s=1.2)])], {'sfx': [('rain', .1)]}),
        ('blue', "It's only *water*.", [S('basement', 'close', night=True, who=['blue'], focusOn='blue', pos={'blue': [0, .6, 0]}, props=[P('cloud', (0, 4.2, -.2), on='blue')])], {'sfx': [('rain', 0)]}),
        ('red', "Give it *back*.", [S('basement', 'close2', night=True, who=['red'], pos={'red': [0, .6, 10]}, moods={'red': 'mad'})], {}),
        ('n', "He wouldn't. So I sat down *under* it.", [S('basement', C((.4, 2.8, 9), (0, 2.0, 0)), night=True, pos={'red': [-.85, 0, 12], 'blue': [.85, 0, -12]}, acts={'red': 'sit', 'blue': 'sit'}, moods={'red': 'blank', 'blue': 'smile'}, props=[P('cloud', (0, 4.7, 0), s=1.3, rain=.5)])], {'sfx': [('rain', .3)]}),
        ('n', "It rains half as hard on *two*.", [S('basement', C((-2.2, 2.4, 7), (0, 1.9, 0)), night=True, pos={'red': [-.85, 0, 12], 'blue': [.85, 0, -12]}, acts={'red': 'sit', 'blue': 'sit'}, moods={'red': 'smile', 'blue': 'smile'}, props=[P('cloud', (0, 4.7, 0), s=1.3, rain=.3)])], {}),
        ('n', "Then Mrs. Kim came down. By Friday it was the whole *street*. You could barely feel it.",
         [S('basement', C((1, 3.4, 10), (0, 1.9, -1)), night=True, who=['red', 'blue', 'kim'], pos={'red': [-1.5, 0, 12], 'blue': [0, .1, 0], 'kim': [1.5, 0, -12]}, acts={'red': 'sit', 'blue': 'sit', 'kim': 'sit'}, moods={'kim': 'smile'}, props=[P('cloud', (0, 4.7, 0), s=1.3, rain=.15)]),
          S('basement', C((0, 5.4, 12.5), (0, 1.6, -1)), night=True, who=['red', 'blue', 'kim', 'mail', 'mayor'], pos={'red': [-1.0, 1.2, 8], 'blue': [1.0, 1.2, -8], 'kim': [3.0, .8, -20], 'mail': [-3.0, .8, 20], 'mayor': [0, -.9, 0]}, acts={k: 'sit' for k in ('red', 'blue', 'kim', 'mail', 'mayor')}, moods={'red': 'grin', 'blue': 'grin', 'mayor': 'grin'}, extras=6, crowdat=[0, -3], line=1.7, crowdact='sit', crowdmood='grin', props=[P('cloud', (0, 5.6, -.6), s=1.1, rain=.06, c='#dfe6ee')])], {'sfx': [('chime', 2.4)]}),
    ]),
    # rewritten 2026-12-21 (was: "future me tried to keep it for himself", which contradicted its own premise). Now both
    # brothers got a text, the two texts disagree, and both are right
    'soup': dict(counter=None, beats=[
        ('n', "In this town, your future self sends you one text. *One*.", [S('town', C((0, 3.2, 12), (0, 2.8, 4)), who=[], extras=5, crowdmood='shock', props=[P('phone', (0, 2.9, 5), text='HEY.|IT\'S YOU.', ry=-10)])], {'sfx': [('ding', .1)]}),
        ('n', "The mayor's said: run for *mayor*.", [S('town', 'close', who=['mayor'], focusOn='mayor', pos={'mayor': [-.95, 4, 10]}, moods={'mayor': 'grin'})], {}),
        ('n', "Mine said: do not eat the *soup*.", [S('town', C((0, 3.2, 12), (0, 2.6, 4)), who=[], props=[P('phone', (0, 2.9, 5), text='DO NOT|EAT THE|SOUP', ry=6)])], {'sfx': [('ding', .7)]}),
        ('n', "So. Nine years. No *soup*.", [S('kitchen', C((0, 3.6, 7), (0, 2.0, 0)), who=['red'], pos={'red': [0, -1.1, 0]}, moods={'red': 'blank'}, acts={'red': 'shrug'}, props=[P('pizza', (0, 1.56, 1.1), s=1.1)])], {}),
        ('n', "My brother Blue got his last week. He wouldn't tell me what it *said*.", [S('town', C((3, 2.8, 11), (0, 2.1, 3.4)), pos={'red': [-1.1, 3.4, 60], 'blue': [1.1, 4.2, 40]}, acts={'red': 'talk', 'blue': 'hold'}, moods={'red': 'worried', 'blue': 'shock'})], {'sfx': [('ding', .4)]}),
        ('n', "Then for my birthday, he made *soup*.", [S('kitchen', C((0, 3.9, 6.4), (0, 1.7, .8), push=1.2), props=[P('bowl', (0, 1.56, 1.1), s=1.3)], moods={'red': 'shock', 'blue': 'worried'})], {'sfx': [('boom', 1.5)]}),
        ('red', "Blue. You *know* about the soup.", [S('kitchen', 'close', who=['red'], moods={'red': 'shock'})], {}),
        ('blue', "*Eat* it.", [S('kitchen', 'eyes', who=['blue'], focusOn='blue', moods={'blue': 'worried'})], {}),
        ('n', "I was sick for a week. I missed the class *trip*.", [S('bedroom', 'bed', who=['red'], acts={'red': 'sleep'}, moods={'red': 'sad'}, props=[P('bowl', (1.6, 0, 1.4))]), S('town', C((4, 3, 14), (0, 2, 0)), who=[], props=[P('bus', (-3, 0, 1), to=(1.5, 0, -10), ry=65)])], {}),
        ('n', "The bus got lost for eleven days. They ate the *seats*.", [S('hill', C((0, 2.6, 17), (0, 3.4, 0)), night=True, who=[], extras=5, crowdat=[0, 5.5], line=1.8, crowdmood='shock', props=[P('bus', (0, .6, .5), rz=-7)])], {'sfx': [('error', 1.8)]}),
        ('n', "So I looked at Blue's *phone*.", [S('town', C((0, 3.2, 12.4), (0, 2.6, 4), push=.9), who=[], props=[P('phone', (0, 2.9, 5), text='MAKE HIM|THE SOUP', ry=-6)])], {'sfx': [('ding', .8)]}),
        ('red', "Then why did mine say *don't*?", [S('kitchen', 'close2', who=['red'], moods={'red': 'worried'})], {}),
        ('blue', "...it's really *bad* soup.", [S('kitchen', 'two', moods={'red': 'blank', 'blue': 'sad'}, props=[P('bowl', (0, 1.56, 1.1), s=1.3)])], {}),
    ]),
    # starts INSIDE the changed world: a man in the sky says don't let go, and the rule comes after. Plants: the mayor's couch,
    # the double knot. Turn: he had something to hold on to. Ending: the couch
    'noon': dict(counter='SECONDS OF NOON', beats=[
        ('red', "Don't let *go*!", [S('town', C((1.9, 1.3, 12.5), (-.1, 4.3, 1)), pos={'red': [-1.4, 1, 12, 5.4], 'blue': [1.4, 3, -20]}, tilt={'red': 26}, acts={'red': 'float', 'blue': 'hold'}, moods={'red': 'shock', 'blue': 'mad'},
             props=[P('rope', a='blue', b='red'), P('car', (4.2, 5.6, -11), to=(4.4, 7.4, -11), rz=24, spin=.15), P('piano', (-5.2, 7.2, -12), to=(-5.0, 9.4, -12), rz=-20, spin=-.2), P('dog', (3.2, 3.6, -1), to=(3.3, 5.2, -1), rz=30, ry=200)])], {'n': 60, 'sfx': [('whoosh', .05), ('bell', .1)]}),
        ('n', "In this town, gravity quits at *noon*. For one minute.",
         [S('town', C((2, 2.4, 16), (0, 5.4, -4)), who=['kim', 'mail'], pos={'kim': [-2.2, 0, 15, 3.4], 'mail': [2.3, -1, -15, 5.0]}, go={'kim': [-2.4, 0, 5.2], 'mail': [2.5, -1, 7.0]}, tilt={'kim': 14, 'mail': -28}, acts={'kim': 'float', 'mail': 'fall'}, moods={'kim': 'blank', 'mail': 'shock'}, extras=6, crowdat=[0, -6, 4], line=2.0, crowdact='float', crowdmood='shock',
             props=[P('clock', (0, 8.6, -9), hour=12, s=1.2), P('bus', (-6, 7, -20), to=(-5, 10, -20), rz=16, spin=.1)]), S('town', 'board', who=[], card='12:00|TIE ON')], {'n': 57}),
        ('n', "So you tie yourself to something *heavy*. The mayor picked a *couch*.",
         [S('town', C((2.4, 1.5, 12), (0, 3.0, 0)), who=['mayor'], pos={'mayor': [0, .15, 0, .9]}, go={'mayor': [0, .15, 5.6]}, acts={'mayor': 'sit'}, moods={'mayor': 'blank'}, props=[P('couch', (0, 0, 0), to=(0, 4.7, 0), c='#4f8fd0')])], {'sfx': [('whoosh', 1.6)]}),
        ('n', "Past the clouds, you don't come *down*. That was *March*.",
         [S('town', C((-1.5, 28, 17), (0, 33, 0)), who=['mayor'], pos={'mayor': [0, .15, 10, 31.4]}, go={'mayor': [0, .15, 35]}, acts={'mayor': 'sit'}, moods={'mayor': 'worried'}, props=[P('couch', (0, 30.5, 0), to=(0, 34.1, 0), c='#4f8fd0')] + [P('cloud', (x, y, z), s=q, c='#ffffff', dry=1) for x, y, z, q in ((-4.5, 30, -3, 2.6), (4.6, 31.5, -5, 3.0), (-1, 27.5, 3, 2.2), (3.4, 28, 4, 1.8))])], {}),
        ('n', "So every day, my brother Blue holds my *rope*. *Double* knot.",
         [S('town', C((-2, 2.2, 13), (0, 3.4, 1)), pos={'red': [1.3, 1, -10, 4.0], 'blue': [-1.2, 3, 20]}, acts={'red': 'float', 'blue': 'hold'}, moods={'red': 'grin'}, props=[P('rope', a='blue', b='red')])], {'n': 60}),
        ('n', "Yesterday we had a *fight*. He tied it without *talking*.", [S('town', C((0, 2.7, 11), (0, 2.1, 3)), pos={'red': [-1.2, 3.4, -50], 'blue': [1.2, 3.4, 55]}, moods={'red': 'mad', 'blue': 'mad'}, acts={'red': 'still', 'blue': 'still'})], {}),
        ('n', "It was a *single* knot.", [S('town', 'eyes', who=['red'], moods={'red': ['blank', 'shock']})], {'n': 55, 'sfx': [('tick', .3), ('tick', .8), ('pop', 1.2)]}),
        ('n', "Blue had the whole swing to *hold on* to.", [S('town', C((-2.4, 2.6, 8), (-5.2, 3.0, -1.6)), who=['blue'], pos={'blue': [-3.6, -1.0, -20, .5]}, tilt={'blue': 10}, acts={'blue': 'float'}, moods={'blue': 'shock'})], {'n': 41}),
        ('n', "He looked up at me. And he let *go*.",
         [S('town', C((0, 1.0, 9), (0, 9, -3)), who=['red'], pos={'red': [0, -2, 0, 9]}, go={'red': [.4, -2, 14]}, tilt={'red': 30}, acts={'red': 'fall'}, moods={'red': 'shock'}), S('town', C((-1.4, 1.4, 11), (-3.0, 4, -1), t2=(-2.6, 7, -1)), who=['blue'], pos={'blue': [-3.6, -1, 0, .5]}, go={'blue': [-2.6, -1, 8]}, acts={'blue': 'float'}, moods={'blue': 'mad'})], {'n': 30, 'sfx': [('whoosh', 1.4)]}),
        ('red', "Why would you *do* that?", [S('town', C((1.4, 23.5, 9), (0, 26, 0)), pos={'red': [-1.3, 0, 40, 25.4], 'blue': [1.5, .4, -40, 23.0]}, go={'red': [-1.2, 0, 26], 'blue': [1.3, .4, 24.4]}, tilt={'red': 14, 'blue': -10}, acts={'red': 'float', 'blue': 'float'}, moods={'blue': 'blank'})], {'n': 12}),
        ('blue', "You were getting *small*.", [S('town', C((.6, 26.6, 6.2), (0, 26.4, 0)), who=['blue'], pos={'blue': [0, 0, 0, 24]}, tilt={'blue': -6}, acts={'blue': 'float'}, moods={'blue': 'sad'})], {'n': 4}),
        ('n', "Now we're both past the *clouds*. And something bumped my *head*.",
         [S('town', C((0, 41, 13), (0, 34, -4)), pos={'red': [-1.2, 0, 20, 33], 'blue': [1.2, 0, -20, 33.4]}, tilt={'red': 12, 'blue': -14}, acts={'red': 'float', 'blue': 'float'}, moods={'red': 'worried', 'blue': 'worried'}, props=[P('cloud', (x, y, z), s=q, c='#ffffff', dry=1) for x, y, z, q in ((-4.2, 29, -4, 2.4), (4, 28, -6, 3), (0, 26, 1, 2))]),
          S('town', C((1.6, 34.6, 9.5), (0, 37.0, 0)), who=['red'], pos={'red': [0, .2, 0, 33.4]}, acts={'red': 'lookup'}, moods={'red': 'shock'}, fx='hit', hitat=.4, props=[P('couch', (0, 41, 0), to=(0, 37.9, 0), ease='drop', land=.4, c='#4f8fd0')])], {'n': 0, 'sfx': [('bell', .4), ('thud', 2.5)]}),
        ('mayor', "*Shoes* off.", [S('town', C((1.6, 39.4, 8.6), (0, 39.6, 0)), who=['mayor'], pos={'mayor': [0, .15, 0, 37.9]}, acts={'mayor': 'sit'}, moods={'mayor': 'blank'}, props=[P('couch', (0, 37, 0), c='#4f8fd0')] + [P('cloud', (x, y, z), s=q, c='#ffffff', dry=1) for x, y, z, q in ((-5, 37, -5, 2.6), (5, 39, -7, 3.0))])], {}),
        ('n', "It's *nice* up here.", [S('town', C((0, 39, 15), (0, 39.0, 0)), who=['red', 'mayor', 'blue'], pos={'red': [-2.4, .15, 6, 37.9], 'mayor': [0, .15, 0, 37.9], 'blue': [2.4, .15, -6, 37.9]}, acts={'red': 'sit', 'blue': 'sit', 'mayor': 'sit'}, moods={'red': 'smile', 'blue': 'smile', 'mayor': 'blank'},
             props=[P('couch', (0, 37, 0), c='#4f8fd0', s=1.55), P('piano', (5.4, 34, -9), to=(5.8, 40, -9), rz=20, spin=.2)] + [P('cloud', (x, y, z), s=q, c='#ffffff', dry=1) for x, y, z, q in ((-5, 36, -5, 2.6), (0, 34.6, 2, 2.4), (4, 43, -9, 3.0))])], {}),
    ]),
}
CUT = {
    # 2026-12-21, out of the rotation (their caption banks stay: clips already rendered may still be booked)
    'grow': "compliments grow you, insults shrink you: the turn is an insult routine, the picture is one man getting taller in the same street",
    'sleep': "ten of its thirteen shots were the same bed; the ending is dream's, told less well",
}
