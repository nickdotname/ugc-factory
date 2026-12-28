"""The Loose Change's show (@the.loose.change): Dylan (red) and Nick (blue) have 30 days to get @close__quarters to 1,000 followers
before Gary, their landlord, turns the practice room into a pickleball court. Viewers choose the next move, A or B, in the poll
or the comments.

2026-12-22, second version (Dylan on the first: "the voice and plot ... need to be greatly improved, his is way better"). What
@helpveil's episodes do, and ours now do: ONE narrator tells a story in the third person, every sentence has its own picture; the
first line is who / how long / or else; each episode is a small plot (a plan, a limit, it goes wrong, a turn nobody saw, the song
wins somebody over, a new problem) and ends on a scoreboard and a choice. His characters, jokes, sets and lines stay his.
Gary, the flyers and the money are fiction. The follower count is @close__quarters' own on the day ({n}; the day opens on {m},
one less, so the story's new follower lands on the true number), and the next episode does what won the vote.

An episode is paragraphs, each read in one breath (that is what makes it sound told, not assembled): [(words, shot), ...].
shot: cam, cast {who: (act, x, z, yaw)}, prop, set, stamp (text, colour, word it lands on), hold (seconds after), cues (words that
pop the prop's parts), dm [(by, text, word or seconds)], look, vote, count (the meter changes on this word), go {who: (x, z)}
(walks there during the shot), move (the camera travels this far during it), mic / paddle [who holds one]. The song's shot may be
a list [(seconds after the first word, shot), ...]."""
GOAL, DAYS = 1000, 30
P = lambda act, x, z=0, yaw=0, *y: (act, x, z, yaw, *y)
DUO = lambda r, b: dict(red=P(r, -.47, 0, .2), blue=P(b, .47, 0, -.2))
CHAT0 = [('l', 'why is there a flyer on my car', .1)]
E = {1: [
    [("This is Close Quarters.", dict(cam='two', cast=DUO('jam', 'jam'), stamp=('DAY 1', 'red', 0))),
     ("They have thirty days to hit a thousand followers,", dict(cam='two', cast=DUO('hopeful', 'hopeful'), set='coral', stamp=('30 DAYS', 'yellow', 'thirty'))),
     ("or their landlord turns their practice room into a pickleball court.", dict(cam='court', prop='court:', cast=dict(gary=P('proud', -.25, .55, .12)), hold=.12))],
    [("Right now, they have {m}.", dict(cam='prop', prop='page:{m}')),
     ("They made a whole album in this room. Fifteen songs.", dict(cam='two', cast=DUO('talk', 'nod'), stamp=('15 SONGS', 'red', 'fifteen'))),
     ("And Gary, the landlord, is already measuring.", dict(cam='trio', set='sun', cast=dict(red=P('freeze', -.74, -.1, .15), blue=P('look', -.02, -.05, .1), gary=P('measure', .80, .1, -.3)), look=dict(blue=[1, .1], red=[1, .1]), hold=.35))],
    [("So Dylan has an idea.", dict(cam='redX', cast=dict(red=P('idea', -.47, 0, .1)))),
     ("One thousand flyers.", dict(cam='two', set='coral', cast=DUO('point', 'look'), stamp=('1,000 FLYERS', 'white', 'one'))),
     ("But the print shop charges ten cents a page,", dict(cam='prop', prop='price:')),
     ("and they have eleven dollars.", dict(cam='prop', prop='money:', stamp=('$11', 'green', 'eleven'))),
     ("So, a hundred and ten flyers.", dict(cam='prop', prop='stack:', hold=.1))],
    [("They tape them to every pole,", dict(cam='prop', prop='poles:', cues=['tape', 'every', 'pole'])),
     ("every bus stop,", dict(cam='propX', prop='poles:', cues=[-1.0, -1.0, -1.0], set='coral')),
     ("and one very slow dog.", dict(cam='prop', prop='dog:', hold=.3))],
    [("And by six o'clock, they have one new follower.", dict(cam='prop', prop='page:{n}', stamp=('+1', 'yellow', 'one'), count='one', hold=.25)),
     ("It's Gary.", dict(cam='garyX', set='plum', cast=dict(gary=P('phone', 0)), look=dict(gary=[0, .1]), hold=.35))],
    [("He wants to know why there's a flyer on his car.", dict(dm=[('l', 'why is there a flyer on my car', 'why')])),
     ("Nick apologizes, four different ways.", dict(dm=CHAT0[:0] + [('l', 'why is there a flyer on my car', -9), ('r', 'sorry', 'apologizes'), ('r', 'so sorry', 'four'), ('r', 'SORRY gary', 'different'), ('r', 'that was the dog', 'ways')], hold=.55)),
     ("But Gary stops answering.", dict(cam='blueX', cast=dict(blue=P('sulk', .47, 0, -.1)), look=dict(blue=[0, -.8]))),
     ("Because the flyer has a QR code on it,", dict(cam='prop', prop='qr:')),
     ("and he just scanned it.", dict(cam='car', prop='car:', cast=dict(gary=P('phone', 0, -.12)), hold=.1))],
    ('song', ('wont-be-the-same-again.1',), dict(cam='carX', prop='car:', cast=dict(gary=P('groove', 0, -.12)))),
    [("He sits in that car for forty minutes.", dict(cam='carW', prop='car:', cast=dict(gary=P('groove', 0, -.12)), stamp=('40 MINUTES', 'yellow', 'forty'), hold=.2)),
     ("And then, finally, he texts back.", dict(dm=[('s', '6:47 PM', -9), ('l', '...', 'finally')], hold=.35)),
     ("It's good.", dict(dm=[('s', '6:47 PM', -9), ('l', 'its good', 0)], hold=.3))],
    [("Good enough to save the room?", dict(cam='two', cast=DUO('hopeful', 'hopeful'), set='coral', hold=.1)),
     ("No.", dict(dm=[('s', '6:47 PM', -9), ('l', 'its good', -9), ('r', 'good enough to keep the room??', -9), ('l', 'no', 0)], hold=.35)),
     ("He also fines them fifty dollars. For littering.", dict(cam='prop', prop='ticket:', hold=.25))],
    [("So that's day one.", dict(cam='two', cast=DUO('slump', 'slump'))),
     ("{n} followers. Negative fifty dollars. And one real fan,", dict(cam='prop', prop='board:{n};FOLLOWERS;#3a8fe0|-$50;MONEY;#e8503a|1;REAL FAN;#5fae52', cues=['{n}', 'negative', 'one'])),
     ("who is evicting them.", dict(cam='garyX', set='sea', cast=dict(gary=P('proud', 0)), hold=.45))],
    [("Tomorrow, they can only afford one move.", dict(cam='two', cast=DUO('talk', 'arms'))),
     ("A, play a show in the laundromat downstairs.", dict(cam='prop', prop='laundromat:', vote='A')),
     ("Or B, get Gary to sing on the next song.", dict(cam='garyV', set='plum', cast=dict(gary=P('freeze', 0)), vote='B')),
     ("You decide.", dict(cam='twoV', cast=DUO('point', 'hopeful'), vote='how', hold=1.1))]]}
# Day 2 (2026-12-23). Day 1's comments held one vote, for B, and the show says so. The song's own words are the plot: Gary sings "make
# new friends", and they come. Second look: the dog of day 1, its flyer still on, walks in during the song; one dog ends up on Gary's head.
_ROOM = lambda r, g, b: dict(red=P(r, -.80, .1, .2), gary=P(g, 0, .3), blue=P(b, .80, .1, -.2))
_T2 = [('s', '9:12 PM', -9)]
E[2] = [
    [("This is Close Quarters.", dict(cam='two', cast=DUO('jam', 'jam'), stamp=('DAY 2', 'red', 0))),
     ("They have twenty-nine days to hit a thousand followers,", dict(cam='two', cast=DUO('hopeful', 'hopeful'), set='coral', stamp=('29 DAYS', 'yellow', 'twenty'))),
     ("or Gary turns their practice room into a pickleball court.", dict(cam='court', prop='court:', cast=dict(gary=P('proud', -.75, .55, .3)), go=dict(gary=(.3, .55)), hold=.1))],
    [("Yesterday, you voted. And the votes are in.", dict(cam='prop', prop='ballot:', cues=['votes'])),
     ("There was one.", dict(cam='two', set='coral', cast=DUO('freeze', 'freeze'), stamp=('1 VOTE', 'yellow', 'one'), hold=.3)),
     ("So, in a landslide, Gary is on the next song.", dict(cam='prop', prop='board:1;GARY;#5fae52|0;LAUNDROMAT;#e8503a', cues=['so', 'landslide'], hold=.1))],
    [("Gary says he does not sing.", dict(cam='garyX', set='plum', cast=dict(gary=P('refuse', 0)))),
     ("He says it into his own microphone.", dict(cam='gary', set='sea', cast=dict(gary=P('speak', 0)), mic=['gary'], stamp=('HIS OWN MIC', 'yellow', 'own'), hold=.3))],
    [("They have negative fifty dollars,", dict(cam='two', set='coral', cast=DUO('shrug', 'slump'), stamp=('-$50', 'red', 'negative'))),
     ("so the recording booth is Nick, holding a blanket.", dict(cam='booth', prop='blanket:', cast=dict(blue=P('hold', 0, -.1)), hold=.2))],
    [("Dylan hits record.", dict(cam='redX', cast=dict(red=P('point', -.47, 0, .1)))),
     ("And Gary sings.", dict(cam='gary', set='plum', cast=dict(gary=P('mic', 0)), mic=['gary'], move=(0, 0, -.7)))],
    ('song', ('silver-and-gold.2',), [
        (0, dict(cam='garyX', set='plum', cast=dict(gary=P('sing', 0)), mic=['gary'], sing=1)),
        (2.1, dict(cam='room', prop='pack:0', cast=_ROOM('look', 'sing', 'look'), mic=['gary'], sing=1)),
        (4.3, dict(cam='room', prop='pack:1', set='coral', cast=_ROOM('jam', 'sing', 'jam'), mic=['gary'], sing=1, move=(0, 0, -.8))),
        (6.4, dict(cam='garyX', set='sea', cast=dict(gary=P('sing', 0)), mic=['gary'], sing=1, move=(.3, 0, -.3)))]),
    [("It turns out, Gary is incredible.", dict(cam='two', cast=DUO('hopeful', 'hopeful'))),
     ("Then he goes for the high note.", dict(cam='garyX', set='plum', cast=dict(gary=P('high', 0)), mic=['gary'], move=(0, 0, -.5))),
     ("Nobody can hear it.", dict(cam='room', prop='pack:0', set='sea', cast=_ROOM('blank', 'high', 'shrug'), mic=['gary'], hold=.55))],
    [("Nobody, except dogs.", dict(cam='prop', prop='dog:alert', hold=.3)),
     ("Every dog in the neighborhood.", dict(cam='run', prop='run:', hold=.25))],
    [("Twelve dogs. One practice room.", dict(cam='room', prop='pack:12', cast=_ROOM('freeze', 'freeze', 'freeze'), stamp=('12 DOGS', 'red', 'twelve'), hold=.45)),
     ("And they love him.", dict(cam='roomX', prop='pack:12', set='coral', cast=_ROOM('look', 'glad', 'look'), hold=.2))],
    [("But the building has a rule. No dogs. Fifty dollars each.", dict(cam='prop', prop='sign:NO DOGS;$50 EACH')),
     ("It's Gary's rule.", dict(cam='garyX', set='plum', cast=dict(gary=P('freeze', 0)), hold=.35)),
     ("And Gary can't fine Gary. So he fines them.", dict(cam='prop', prop='ticket:12 DOGS;$600', hold=.3))],
    [("That night, he texts them.", dict(dm=_T2 + [('l', '...', 'texts')], hold=.2)),
     ("Best day of my life.", dict(dm=_T2 + [('l', 'best day of my life', 0)], hold=.3)),
     ("So, they can keep the room?", dict(cam='two', cast=DUO('hopeful', 'hopeful'), set='coral', hold=.1)),
     ("No.", dict(dm=_T2 + [('l', 'best day of my life', -9), ('r', 'so we can keep the room??', -9), ('l', 'no', 0)], hold=.35))],
    [("So that's day two.", dict(cam='two', cast=DUO('slump', 'slump'))),
     ("Still {n} followers. Negative six hundred and fifty dollars. And twelve new fans,", dict(cam='prop', prop='board:{n};FOLLOWERS;#3a8fe0|-$650;MONEY;#e8503a|12;NEW FANS;#5fae52', cues=['still', 'negative', 'twelve#2'])),
     ("who are all dogs.", dict(cam='dogs', prop='dogs:', set='sea', hold=.45))],
    [("Tomorrow, they get one move.", dict(cam='two', cast=DUO('talk', 'arms'))),
     ("A, start a choir with twelve dogs.", dict(cam='choirV', prop='choir:', vote='A')),
     ("Or B, play Gary at pickleball. Winner keeps the room.", dict(cam='courtV', prop='court:', cast=dict(red=P('proud', -.68, .35, .35), gary=P('proud', .42, .35, -.35)), paddle=['red'], vote='B')),
     ("You decide. Last time, it only took one vote.", dict(cam='twoV', cast=DUO('point', 'hopeful'), vote='how', hold=1.0))]]
VOTE = {1: ('a show in the laundromat', 'Gary on the next song'), 2: ('a choir of twelve dogs', 'play Gary for the room'), 3: ('What do they give Gary for Christmas?',), 4: ('What is Gary secretly scared of?',)}
WAS = {2: 312}      # @close__quarters' count when the day opens ({m}); without an entry, one less than {n}
WAS[3] = 312
WAS[4] = 312


# From day 3 (Dylan, 2026-12-24): somebody who has never seen the show must be able to follow it, so the stakes are said again at the top, ONE
# clear thing happens, and the end is one open question whose top comment is what happens tomorrow (VOTE[day] = the question alone; the shots
# are vote='ask' and vote='how'). Never say how many voted unless somebody has counted strangers.
_XMAS = dict(set='night', snow=1)
E[3] = [
    [("This is Close Quarters.", dict(cam='two', cast=DUO('jam', 'jam'), stamp=('DAY 3', 'red', 0))),
     ("They have twenty-eight days to hit a thousand followers,", dict(cam='two', cast=DUO('hopeful', 'hopeful'), set='coral', stamp=('28 DAYS', 'yellow', 'twenty'))),
     ("or Gary, their landlord, turns their practice room into a pickleball court.", dict(cam='court', prop='court:', cast=dict(gary=P('proud', -.75, .55, .3)), go=dict(gary=(.3, .55)), hold=.1))],
    [("Right now, they have {n}. Same as yesterday.", dict(cam='prop', prop='page:{n}', hold=.1)),
     ("But yesterday, Gary sang a note only dogs can hear.", dict(cam='garyX', set='sea', cast=dict(gary=P('high', 0)), mic=['gary'], move=(0, 0, -.4))),
     ("So now they also have twelve dogs.", dict(cam='room', prop='pack:12', cast=_ROOM('freeze', 'arms', 'shrug'), stamp=('12 DOGS', 'red', 'twelve'), hold=.2))],
    [("It's Christmas Eve. So Dylan has a plan.", dict(cam='redX', cast=dict(red=P('idea', -.47, 0, .1)), **_XMAS)),
     ("A choir of twelve dogs.", dict(cam='choir', prop='choir:xmas', set='plum', hold=.1)),
     ("They sing at every door, and everyone who likes it follows the band.", dict(cam='two', set='coral', cast=DUO('talk', 'nod'))),
     ("Nick writes all the parts. They all say woof.", dict(cam='blueX', cast=dict(blue=P('talk', .47, 0, -.1)), stamp=('WOOF', 'yellow', 'woof'), hold=.15))],
    [("The first door is Gary's.", dict(cam='prop', prop='door:', **_XMAS)),
     ("And the dogs are perfect. Nobody barks.", dict(cam='choir', prop='choir:xmas', move=(0, 0, -1.2), **_XMAS)),
     ("Gary almost cries.", dict(cam='garyX', cast=dict(gary=P('glad', 0)), hold=.15, **_XMAS)),
     ("And then the band starts to play.", dict(cam='two', cast=DUO('jam', 'jam'), **_XMAS))],
    ('song', ('evil-close-quarters.1',), [
        (0, dict(cam='choir', prop='choir:xmas', sing=1, move=(0, 0, -.6), **_XMAS)),
        (1.5, dict(cam='propX', prop='dog:alert', sing=1, **_XMAS)),
        (2.45, dict(cam='run', prop='run:', sing=1, **_XMAS)),
        (4.0, dict(cam='two', cast=DUO('freeze', 'look'), sing=1, **_XMAS))], 28.95),
    [("There is one word in that song that every dog knows.", dict(cam='two', set='coral', cast=DUO('look', 'freeze'))),
     ("Play.", dict(cam='prop', prop='dog:alert', set='coral', stamp=('PLAY', 'yellow', 'play'), hold=.4))],
    [("The dogs run straight past Gary, into his house,", dict(cam='run', prop='run:', set='plum')),
     ("and come back with a ball each.", dict(cam='dogs', prop='dogs:balls', set='sun', hold=.15)),
     ("His pickleballs. Every one he owns.", dict(cam='garyX', set='plum', cast=dict(gary=P('freeze', 0)), hold=.35))],
    [("And you cannot have a pickleball court without a ball.", dict(cam='court', prop='court:noball', cast=dict(gary=P('sulk', 0, .4)))),
     ("So the room is saved?", dict(cam='two', set='coral', cast=DUO('hopeful', 'hopeful'), hold=.1)),
     ("No.", dict(dm=[('s', '7:12 PM', -9), ('r', 'so the room is saved??', -9), ('l', 'no', 0)], hold=.35)),
     ("He bills them ten dollars a ball. For the drool.", dict(cam='prop', prop='ticket:DOG DROOL;$120', hold=.3))],
    [("So that's day three.", dict(cam='two', cast=DUO('slump', 'slump'))),
     ("Still {n} followers. Negative seven hundred and seventy dollars. And a dozen wet pickleballs,", dict(cam='prop', prop='board:{n};FOLLOWERS;#3a8fe0|-$770;MONEY;#e8503a|12;PICKLEBALLS;#5fae52', cues=['still', 'negative', 'dozen'])),
     ("which nobody wants back.", dict(cam='dogs', prop='dogs:balls', set='sea', hold=.4))],
    [("But tomorrow is Christmas.", dict(cam='two', cast=DUO('hopeful', 'hopeful'), **_XMAS)),
     ("So what do they give Gary, to save the room?", dict(cam='choirV', prop='gift:', vote='ask', hold=.1)),
     ("You decide. The top comment is what happens.", dict(cam='twoV', cast=DUO('point', 'hopeful'), vote='how', hold=1.2))]]
CAPTION = {3: """Follow @close__quarters. They need 1,000 followers in 28 days or Gary, their landlord, turns their practice room into a pickleball court.

Day 3. Tomorrow is Christmas. What do they give Gary to save the room?
The top comment is what happens.

🎧 {name} by @close__quarters, off EDUCATION #claymation #bandlife #animation #indiemusic #psychedelichiphop"""}      # {name}: post_file.py fills it


# Day 4 (2026-12-25). Day 3's top comment was "a kayak". A gift that is taken literally: no paddle, but Gary owns one kind of paddle. The song
# (Hair of the Dog) runs from its own first second to its line about the mile, so the band's line has to come before 23.3 s of the episode.
# From here on nobody is named but Gary: "this band", the red hat and the blue one.
_RIVER = lambda act, v='', **b: dict(cam='river', prop='river:' + v, set='sky', cast=dict(gary=P(act, 0)), boat=b)
E[4] = [
    [("Day four.", dict(cam='two', cast=DUO('jam', 'jam'), stamp=('DAY 4', 'red', 0))),
     ("This band has twenty-seven days", dict(cam='two', set='coral', cast=DUO('hopeful', 'hopeful'), stamp=('27 DAYS', 'yellow', 'twenty'))),
     ("to save their practice room.", dict(cam='twoV', set='sea', cast=DUO('freeze', 'freeze'), stamp=('SAVE THE ROOM', 'white', 'save'))),
     ("They need a thousand followers, or Gary, their landlord, makes it a pickleball court.", dict(cam='court', prop='court:', cast=dict(gary=P('proud', -.75, .55, .3)), go=dict(gary=(.3, .55))))],
    [("You picked his Christmas present. The top comment said, a kayak.", dict(cam='prop', prop='comment:a kayak', cues=['top', 'kayak'])),
     ("So Gary gets a kayak.", dict(cam='carry', prop='kayak:gift', cast=dict(red=P('carry', -.62, .1, .12), blue=P('carry', .62, .1, -.12)), **_XMAS)),
     ("Maybe he forgets about pickleball.", dict(cam='garyX', cast=dict(gary=P('glad', 0)), **_XMAS)),
     ("But they forgot the paddle.", dict(cam='two', set='coral', cast=DUO('freeze', 'look')))],
    [("Luckily, Gary owns a paddle. A pickleball paddle.", dict(cam='two', set='plum', cast=dict(gary=P('proud', 0)), stamp=('WRONG PADDLE', 'yellow', 'pickleball'))),
     ("So off he goes.", dict(_RIVER('row', '', x=-.5, to=.4, yaw=-.75), cam='riverX')),
     ("An hour later, he is a mile away.", dict(_RIVER('row', 'mile', x=-.75, to=.55, yaw=-.75)))],
    ('song', ('hair-of-the-dog.2',), [
        (0, dict(_RIVER('row', 'mile', x=.1, spin=1.9, yaw=-.7), sing=1)),
        (1.35, dict(_RIVER('shrug', '', x=0, yaw=-1.15), cam='riverX', sing=1))], 25.85),
    [("The band texts him. Gary says he is not lost.", dict(dm=[('s', '4:40 PM', -9), ('r', 'gary where are you', 'texts'), ('l', 'not lost', 'not')])),
     ("Then he asks if whales bite.", dict(_RIVER('freeze', 'whale', x=-.2, yaw=-1.0), hold=.4))],
    [("So they send their twelve dogs. Long story.", dict(cam='room', prop='pack:12', set='coral', cast=dict(red=P('point', -.8, .1, .2), blue=P('nod', .8, .1, -.2)), stamp=('12 DOGS', 'red', 'twelve'))),
     ("And the dogs tow him all the way home.", dict(_RIVER('glad', 'dogs', x=-.48, yaw=-.75), cam='riverW', hold=.2))],
    [("Gary says it's the best Christmas of his life.", dict(cam='garyX', set='night', snow=1, cast=dict(gary=P('glad', 0)))),
     ("So the room is saved?", dict(cam='two', set='coral', cast=DUO('hopeful', 'hopeful'), hold=.1)),
     ("No.", dict(dm=[('s', '8:15 PM', -9), ('l', 'best christmas of my life', -9), ('r', 'so we can keep the room??', -9), ('l', 'no', 0)], hold=.35))],
    [("He still wants his pickleball court.", dict(cam='court', prop='court:', cast=dict(gary=P('proud', 0, .55, .1)))),
     ("But for now, he needs somewhere to park a kayak.", dict(cam='parked', prop='parked:', set='sun', cast=dict(red=P('slump', -.72, .15, .2), blue=P('look', .72, .15, -.2)), hold=.3)),
     ("And he charges them fifty dollars. For the parking.", dict(cam='prop', prop='ticket:KAYAK PARKING;$50', hold=.25))],
    [("So that's day four.", dict(cam='two', cast=DUO('slump', 'slump'))),
     ("Still {n} followers. Negative eight hundred and twenty dollars. And a kayak where the drums go.", dict(cam='prop', prop='board:{n};FOLLOWERS;#3a8fe0|-$820;MONEY;#e8503a|1;KAYAK;#5fae52', cues=['still', 'negative', 'kayak'], hold=.2))],
    [("Being nice did not work. So tomorrow, they try being scary.", dict(cam='two', set='plum', cast=DUO('idea', 'nod'))),
     ("What is Gary secretly scared of?", dict(cam='garyV', set='sea', cast=dict(gary=P('freeze', 0)), vote='ask', hold=.1)),
     ("You decide. The top comment is what happens.", dict(cam='twoV', cast=DUO('point', 'hopeful'), vote='how', hold=1.2))]]
CAPTION[4] = """Follow @close__quarters. They need 1,000 followers in 27 days or Gary, their landlord, turns their practice room into a pickleball court.

Day 4. The top comment said to give him a kayak. He still wants the court. What is Gary secretly scared of?
The top comment is what happens.

\U0001f3a7 {name} by @close__quarters, off EDUCATION #claymation #bandlife #animation #indiemusic #psychedelichiphop"""


# Day 5 (2026-12-26). Day 4's top comment on "What is Gary secretly scared of?" was "he's scared of pickle ball". So the man who wants a
# pickleball court is scared of pickleball: one ball, and he screams day 2's high note, which only dogs can hear; day 3's twelve dogs come and
# each brings him a ball; he hides behind day 4's kayak. Why he wants the court is the question for day 6. New prop: ball; a comment on two lines.
WAS[5] = 312
VOTE[5] = ('Why does Gary want a pickleball court?',)
_T5 = [('s', '9:26 PM', -9), ('r', 'gary why do you want a court', -9)]
E[5] = [
    [("Day five.", dict(cam='two', cast=DUO('jam', 'jam'), stamp=('DAY 5', 'red', 0))),
     ("This band has twenty-six days", dict(cam='two', set='coral', cast=DUO('hopeful', 'hopeful'), stamp=('26 DAYS', 'yellow', 'twenty'))),
     ("to save their practice room.", dict(cam='twoV', set='sea', cast=DUO('freeze', 'freeze'), stamp=('SAVE THE ROOM', 'white', 'save'))),
     ("They need a thousand followers, or Gary, their landlord, makes it a pickleball court.", dict(cam='court', prop='court:', cast=dict(gary=P('proud', -.75, .55, .3)), go=dict(gary=(.3, .55))))],
    [("Yesterday, they gave Gary a kayak. He still wants the court.", dict(cam='parked', prop='parked:', set='sun', cast=dict(red=P('slump', -.72, .15, .2), blue=P('look', .72, .15, -.2)))),
     ("So today, they try being scary. And you told them what he is scared of.", dict(cam='two', set='plum', cast=DUO('idea', 'nod')))],
    [("The top comment said, he's scared of pickleball.", dict(cam='prop', prop="comment:he's scared of;pickle ball", cues=['top', "he's"], hold=.15)),
     ("Gary. The man who wants a pickleball court.", dict(cam='two', set='coral', cast=DUO('freeze', 'look'), hold=.15))],
    [("So they test it. With one ball.", dict(cam='prop', prop='ball:', set='sky', hold=.1)),
     ("And Gary screams.", dict(cam='garyX', set='plum', cast=dict(gary=P('high', 0)), move=(0, 0, -.4))),
     ("It's his high note. The one only dogs can hear.", dict(cam='two', set='sea', cast=dict(gary=P('high', 0)), stamp=('ONLY DOGS', 'yellow', 'only'), hold=.1))],
    [("So all twelve dogs come running.", dict(cam='run', prop='run:', stamp=('12 DOGS', 'red', 'twelve'))),
     ("And every one of them brings him a ball.", dict(cam='dogs', prop='dogs:balls', set='sun', hold=.1))],
    ('song', ('myth-of-sisyphus.1',), [
        (0, dict(cam='garyX', set='plum', cast=dict(gary=P('freeze', 0)), sing=1, move=(0, 0, -.3))),
        (1.3, dict(cam='dogs', prop='dogs:balls', set='coral', sing=1)),
        (2.5, dict(cam='parked', prop='parked:', set='sea', cast=dict(gary=P('freeze', .34, -.35, 0)), sing=1))]),
    [("Gary hides behind his kayak for two hours.", dict(cam='parked', prop='parked:', set='night', cast=dict(gary=P('freeze', .34, -.35, 0)), stamp=('2 HOURS', 'yellow', 'two'))),
     ("So the room is saved?", dict(cam='two', set='coral', cast=DUO('hopeful', 'hopeful'), hold=.1)),
     ("No.", dict(dm=[('s', '9:20 PM', -9), ('r', 'so we can keep the room??', -9), ('l', 'no', 0)], hold=.35))],
    [("He is terrified of pickleball. And he still wants the court.", dict(cam='court', prop='court:', cast=dict(gary=P('sulk', 0, .4)))),
     ("They ask him why. Gary types for eleven minutes.", dict(dm=[('s', '9:26 PM', -9), ('r', 'gary why do you want a court', 'ask'), ('l', '...', 'types')], hold=.35)),
     ("No reason.", dict(dm=_T5 + [('l', 'no reason', 0)], hold=.4))],
    [("Then he fines them sixty dollars. For the scream.", dict(cam='prop', prop='ticket:ONE SCREAM;$60', hold=.25)),
     ("So that's day five.", dict(cam='two', cast=DUO('slump', 'slump'))),
     ("Still {n} followers. Negative eight hundred and eighty dollars. And one very strange secret.", dict(cam='prop', prop='board:{n};FOLLOWERS;#3a8fe0|-$880;MONEY;#e8503a|1;SECRET;#5fae52', cues=['still', 'negative', 'one'], hold=.2))],
    [("Tomorrow, they find out what it is.", dict(cam='two', set='plum', cast=DUO('idea', 'nod'))),
     ("Why does Gary want a pickleball court?", dict(cam='garyV', set='sea', cast=dict(gary=P('arms', 0)), vote='ask', hold=.1)),
     ("You decide. The top comment is what happens.", dict(cam='twoV', cast=DUO('point', 'hopeful'), vote='how', hold=1.2))]]
CAPTION[5] = """Follow @close__quarters. They need 1,000 followers in 26 days or Gary, their landlord, turns their practice room into a pickleball court.

Day 5. The top comment said he's scared of pickleball. He is. He still wants the court. Why does Gary want a pickleball court?
The top comment is what happens.

\U0001f3a7 {name} by @close__quarters, off EDUCATION #claymation #bandlife #animation #indiemusic #psychedelichiphop"""


# Day 6 (2026-12-27), a ROUGH for Dylan to see. "Let's make something where they do something crazy in order to make money ... we need chaos";
# "They need to do something insane to make their money ... in a clean enough way ... absolutely absurd"; "Fishnets and makeup etc". Two men on a corner in
# fur coats and terrible makeup; it looks like one thing and never is. $880 owed, three jobs at $20 leave $820, and Gary pays
# exactly that himself. The rule comes only at the end: every like and comment is a dollar for the band, whichever choice wins.
WAS[6] = 312
VOTE[6] = ('Stay married. Get half the building.', 'Get divorced. It costs $2,000.')
SHOW = {**globals().get('SHOW', {}), 6: dict(extra=1, drag=1)}
def _E6():
    st = dict(mk=[0, 0], gown=0)
    def S(cam='W6', **k): return dict(st, cam=cam, **k)
    def two(r, b, x=.5, z=.2, **k): return dict(red=P(r, -x, z, .2), blue=P(b, x, z, -.2), **k)
    def corner(r, b): return dict(red=P(r, -.52, .3, .15), blue=P(b, .76, .25, -.15))
    def kerb(r, b): return dict(red=P(r, -1.22, -.35, .5, ), blue=P(b, 1.22, -.35, -.5))
    E = [
    [("This band owes their landlord", S(prop='corner:', cast=corner('arms', 'proud'), sfx=[('hit', 0, .6)])),
     ("eight hundred and eighty dollars.", S('gary', set='sea', cast=dict(gary=P('proud', 0)), stamp=('$880', 'red', 'hundred'), sfx=[('thud', 'eight')])),
     ("So tonight, they are standing on a corner.", S('K6', prop='corner:', cast=corner('proud', 'arms'), move=(0, 0, -.6), debt=(880, 'So'))),
     ("Twenty dollars. Anything.", S('S6', prop='corner:', cast=corner('hopeful', 'hopeful'), move=(0, 0, -.5), sfx=[('ding', 'Twenty'), ('pop', 'Anything')]))],
    [("The first car stops.", S(prop='limo:lady', cast=dict(red=P('hopeful', -.66, 2.1, -.3), blue=P('hopeful', .66, 2.1, .3), mrs=P('blank', 0, 1.0)), car=[-5, 0], foc=2, sfx=[('whoosh', 0)])),
     ("An old lady looks them", S('L6', prop='limo:lady', cast=dict(mrs=P('look', 0, 1.0)), look=dict(mrs=[-.9, -.4]))),
     ("up and down.", S('M6', prop='corner:bare', cast=corner('proud', 'arms'), move=(0, -.5, 0), sfx=[('whoosh', 0, .5)])),
     ("She says she wants to be held.", S('L6', prop='limo:lady', cast=dict(red=P('freeze', -.95, -.3, .4), blue=P('freeze', .95, -.3, -.4), mrs=P('hopeful', 0, 1.0)), bub=[('hold me.', 'wants', 540, 760)], sfx=[('pop', 'wants')], hold=.35)),
     ("Up.", S('T6', prop='bulb:', cast=dict(red=P('glad', -.22, .1, .15), blue=P('glad', .42, .1, -.15), mrs=(('idea', .1, .1, 0, 1.38))), sfx=[('boing', 0)], hold=.25)),
     ("To change a light bulb.", S('T6', prop='bulb:', cast=dict(red=P('hold', -.22, .1, .15), blue=P('hold', .42, .1, -.15), mrs=(('idea', .1, .1, 0, 1.38))), lit=.55, tilt=dict(mrs=.05), bub=[('+$20', 'bulb', 800, 1010)], debt=(860, 'bulb'), sfx=[('ding', .55), ('chime', 'bulb', .6)], hold=.3))]]
    st['mk'] = [1, 1]
    E += [
    [("Then a man runs over, crying.", S(prop='corner:', cast=dict(red=P('look', -.85, .1, .3), blue=P('look', -.15, .0, .3), groom=P('sulk', 2.4, .9, -.6)), go=dict(groom=(.65, .9)), sfx=[('whoosh', 0)])),
     ("His bride ran off,", S('M6', prop='corner:bare', cast=dict(red=P('freeze', -.75, .1, .4), blue=P('freeze', .75, .1, -.4), groom=P('sulk', 0, .7)), bub=[('she took the car', 'bride', 540, 690)], sfx=[('pop', 'bride')])),
     ("and the church is full.", S(prop='church:', cast=dict(groom=P('slump', .0, .1)), sfx=[('bell', 0, .8)]))]]
    st['mk'] = [3, 1]; st['gown'] = 1
    E[-1] += [("Ten minutes later,", S('C6', prop='church:', cast=dict(red=P('freeze', 0, .3)), sfx=[('bell', 0)])),
     ("the red one is getting married.", S(prop='church:', cast=dict(red=P('wave' if 0 else 'freeze', -.36, .3, .25), groom=P('hopeful', .36, .3, -.25)), bub=[('i do?', .5, 330, 800), ('+$20', 'married', 800, 700)], debt=(840, 'married'), sfx=[('chime', 'married')]))]
    E += [
    [("The blue one can't come.", S('C6', prop='corner:bare', cast=dict(blue=P('shrug', 0, .3)))),
     ("Somebody paid him to carry a coffin.", S(prop='coffin:', cast=dict(blue=P('hold', -1.0, .5, .3)), go=dict(blue=(.1, .5)), cof=[-1.0, .1, 1.62, .03], cofz=.5, bub=[('+$20', 'coffin', 800, 1010)], debt=(820, 'coffin'), sfx=[('thud', 0), ('ding', 'coffin')])),
     ("Same church.", S(prop='church:', cast=dict(red=P('look', -.45, -.1, .25), groom=P('look', .25, -.1, -.25), blue=P('hold', 2.6, .9, -.4)), go=dict(blue=(.8, .9)), cof=[2.6, .8, 1.62, 0], cofz=.9, sfx=[('hit', 0)])),
     ("Same time.", S('M6', prop='church:', cast=dict(red=P('freeze', -.42, .2, .2), blue=P('freeze', .42, .2, -.2)), bub=[('hi', .3, 700, 640)], sfx=[('error', .1)], hold=.45))],
    [("And then somebody lets the dogs in.", S(prop='church:dogs', cast=dict(red=P('freeze', -.4, -.1, .2), groom=P('freeze', .4, -.1, -.2)), dogs=.0, sfx=[('bark', .3), ('bark', .7), ('bark', 1.0), ('bark', 1.4)]))],
    ('song', ('evil-close-quarters.1',), [
        (0, S(prop='church:chaos', cast=dict(blue=P('high', -1.4, .75, .2, .62)), go=dict(blue=(1.2, .75)), tilt=dict(blue=.2), cof=[-1.4, 1.2, .05, 0], dogs=.9, sing=1, sfx=[('whoosh', 0), ('bark', .3), ('crack', .5)])),
        (.95, S(prop='church:chaos', cast=dict(blue=P('high', -.9, .75, .2, .62), groom=P('freeze', .55, -.1, -.3)), go=dict(blue=(.5, .75)), tilt=dict(blue=-.25), cof=[-.9, .5, .05, 0], splat=.25, dogs=1.2, sing=1, sfx=[('crash', .25), ('bark', .5), ('bark', .7)])),
        (1.9, S('M6', prop='church:chaos', cast=dict(red=P('high', 1.1, .5, -.2, .62)), go=dict(red=(-.2, .5)), tilt=dict(red=.25), cof=[1.1, -.6, .05, 0], splat=0, dogs=.7, sing=1, sfx=[('boing', 0), ('bark', .3), ('hit', .6)])),
        (2.85, S(prop='church:chaos', cast=dict(red=P('high', -.8, .8, .3, .62), blue=P('high', 0, .8, -.2, .62), groom=P('high', .8, .8, -.3, .62)), go=dict(red=(-.72, .8, 1.0), blue=(.0, .8, 1.35), groom=(.72, .8, .9)), tilt=dict(red=.5, blue=-.5, groom=.4), cof=[-.2, .4, .05, .1], splat=0, dogs=1.4, sing=1, sfx=[('boom', .1), ('bark', .3), ('crash', .55)]))])]
    st['mk'] = [3, 3]
    E += [
    [("The bride throws the bouquet.", S(prop='church:chaos', cast=dict(red=P('glad', -.5, .4, .2)), bq=[[-.1, 1.4], [1.5, 1.9], 1.2], splat=0, dogs=2.2, sfx=[('whoosh', 'throws')])),
     ("And the dead guy catches it.", S('M6', prop='coffin:', cast=dict(dead=P('proud', 0, .7, 0, -.02)), cof=[0, 0, 0, 0], cofz=.75, open=1, bq=[[-1.4, 2.4], [.5, 1.05], .2], bub=[('is there cake?', 'it', 640, 700)], sfx=[('ding', 'catches'), ('pop', 'it')], hold=.85))],
    [("Three jobs, sixty dollars.", S('prop', prop='board:$60;MADE;#5fae52|$820;TO GO;#e8503a', cues=['Three', 'sixty'], set='sun', sfx=[('ding', 'Three'), ('thud', 'sixty')])),
     ("They still owe eight hundred and twenty.", S('K6', prop='corner:', cast=corner('slump', 'slump'), sfx=[('error', .2, .5)])),
     ("Then a black car rolls up, very slowly.", S(prop='limo:', cast=dict(red=P('look', -.6, 2.1, -.5), blue=P('freeze', .6, 2.1, -.5)), car=[-4.4, 0], foc=2, sfx=[('boom', .1, .5)])),
     ("The window comes down.", S('L6', prop='limo:', eyes=1, win=[.2, 1.4], sfx=[('static', .2, .3)]))],
    [("How much,", S('L6', prop='limo:', eyes=1, win=[-2, -1], bub=[('how much?', .05, 540, 700)], sfx=[('pop', .05)], hold=.35)),
     ("for the whole night?", S('M6', prop='corner:bare', cast=dict(red=P('freeze', -.5, .2, .2), blue=P('freeze', .5, .2, -.2)), move=(0, 0, -1.2), sfx=[('hit', 0)], hold=.3)),
     ("The blue one does the math.", S('C6', prop='corner:bare', cast=dict(blue=P('phone', 0, .3)), bub=[('880... take away 60...', .15, 640, 470)], sfx=[('tick', .2), ('tick', .4), ('tick', .6), ('tick', .8)])),
     ("Eight hundred and twenty dollars.", S('M6', prop='corner:bare', cast=dict(red=P('look', -.42, .1, .3), blue=P('idea', .42, .3)), stamp=('$820', 'yellow', 'Eight'), sfx=[('ding', 'Eight')]))],
    [("Deal.", S('L6', prop='limo:', eyes=1, win=[-2, -1], bub=[('deal.', .05, 540, 700)], sfx=[('pop', .05)], hold=.45)),
     ("It's Gary.", S('L6', prop='limo:', cast=dict(gary=P('proud', 0, 1.0)), win=[-2, -1], stamp=('GARY', 'red', 'Gary'), sfx=[('boom', 'Gary')], hold=.5))],
    [("He wants somebody to play pickleball with.", S('courtW', prop='court:', cast=dict(red=P('glad', -.62, .2, .4), gary=P('proud', .62, .2, -.4)), paddle=['red'], rally=1, sfx=[('pop', .4), ('pop', .95), ('pop', 1.5)])),
     ("That is why he wants a court.", S('court', prop='court:', cast=dict(gary=P('hopeful', 0, .3)))),
     ("He is also scared of the ball.", S('courtW', prop='court:', cast=dict(gary=P('high', .62, .2, -.4), red=P('blank', -.62, .2, .4)), paddle=['red'], rally=2, sfx=[('siren', 'scared', .5), ('bark', 'ball')], hold=.3))],
    [("So Gary pays them eight hundred and twenty dollars.", S('W6', prop='cash:', cast=dict(gary=P('hopeful', -.88, .3, .5), blue=P('glad', .88, .3, -.5), red=P('glad', 0, -.6, 0)), cash=[-.55, .55], sfx=[('whoosh', .3), ('ding', 'twenty')])),
     ("Which is exactly what they owe Gary.", S('W6', prop='cash:', cast=dict(gary=P('glad', -.88, .3, .5), blue=P('slump', .88, .3, -.5), red=P('slump', 0, -.6, 0)), cash=[.55, -.55], sfx=[('whoosh', .3), ('ding', 'Gary')])),
     ("The debt is gone.", S('W6', prop='corner:bare', cast=corner('glad', 'glad'), stamp=('$0', 'green', 'debt'), debt=(0, 'debt'), sfx=[('win', 'debt')], hold=.3))],
    [("Then the husband comes over,", S('W6', prop='corner:', cast=dict(red=P('look', -.85, .25, .4), blue=P('look', -.1, .0, .3), groom=P('glad', 2.2, .9, -.4)), go=dict(groom=(.7, .9)))),
     ("to introduce his brother.", S('M6', prop='corner:bare', cast=dict(red=P('hopeful', -.72, .2, .4), groom=P('proud', .3, .5, -.2)), bub=[('meet my brother', 'introduce', 660, 660)], sfx=[('pop', 'introduce')]))],
    ]
    E[-1] += [("It's Gary.", S('W6', prop='corner:bare', cast=dict(red=P('freeze', -.8, .3, .5), groom=P('glad', 0, .2), gary=P('freeze', .78, .4, -.4)), stamp=('GARY', 'red', 'Gary'), sfx=[('boom', 'Gary'), ('crash', 'Gary', .5)], hold=.5)),
     ("The red one just married into the family", S('W6', prop='house:', cast=dict(red=P('freeze', 0, .4), groom=P('glad', -.72, .3, .2), gary=P('sulk', .72, .3, -.2)), stamp=('FAMILY', 'yellow', 'family'), sfx=[('bell', .1)])),
     ("that owns the building.", S('W6', prop='house:', cast=dict(red=P('idea', 0, .4), groom=P('glad', -.72, .3, .2), gary=P('slump', .72, .3, -.2)), move=(0, .7, 1.0), bub=[('uh oh.', 'building', 560, 960)], sfx=[('ding', 'building')], hold=.3))]
    E += [
    [("Tomorrow. A, stay married, and get half the building.", S('twoV', set='coral', cast=dict(red=P('hopeful', -.42, 0, .2), groom=P('hopeful', .42, 0, -.2)), vote='A', sfx=[('pop', .1)])),
     ("Or B, get divorced. That costs two thousand dollars.", S('twoV', set='night', cast=dict(red=P('arms', -.42, 0, .2), gary=P('proud', .42, 0, -.2)), vote='B', sfx=[('pop', .1)])),
     ("You decide.", S('twoV', cast=DUO('point', 'point'), vote='how')),
     ("And every like and comment gives the band one dollar.", S('twoV', cast=DUO('glad', 'glad'), stamp=None, debt=(0, 'And', 'THE BAND HAS'), move=(0, -.1, -.9), bub=[('+$1', 'like', 190, 1380), ('+$1', 'comment', 890, 1380), ('+$1', 'dollar', 540, 1340)], sfx=[('ding', 'like', .7), ('ding', 'comment', .7), ('win', 'dollar', .7)], hold=.5))]]
    for q in E:
        for _l, x in ([] if q[0] == 'song' else q):
            if x.get('stamp', 1) is None: del x['stamp']
    return E
E[6] = _E6()
CAPTION[6] = """Follow @close__quarters.

Day 6. They owe their landlord $880, so they stood on a corner and said yes to anything for $20. It got out of hand.
A: stay married and get half the building. B: get divorced for $2,000. You decide.
Every like and comment gives the band one dollar.

\U0001f3a7 {name} by @close__quarters, off EDUCATION #claymation #bandlife #animation #indiemusic #psychedelichiphop"""


# Day 7: words first, to be read.
E[7] = [
    [("Nobody voted.", {}), ("So Gary, their landlord, did.", {}), ("He picked, stay married.", {})],
    [("Because the red one married Gary's brother.", {}), ("For twenty dollars.", {}), ("So now, the band gets half the building.", {}), ("Gary feels very generous.", {}), ("Then he does the math.", {}), ("They are his landlords.", {})],
    [("So they fine him, with his own rules.", {}), ("One kayak. Fifty dollars.", {}), ("Twelve dogs. Six hundred.", {}), ("Gary screams.", {}), ("No screaming. Sixty.", {})],
    [("They spend it all on suits.", {}), ("And clipboards.", {}), ("By lunch, they fine a pigeon.", {}), ("By dinner, they have mustaches.", {}), ("They turned into Gary.", {})],
    [("Then they go to see their half.", {}), ("It's the bottom half.", {}), ("Gary kept the top.", {}), ("Theirs has the hole,", {}), ("the pipe,", {}), ("and the boiler.", {})],
    [("Fixing it costs nine thousand dollars.", {}), ("They have four.", {}), ("Then Gary calls. He is cold.", {}), ("And a landlord owes you sixty-eight degrees. That's the law.", {})],
    [("So the blue one turns it up.", {}), ("And hits it, with a paddle.", {})],
    ('song', ('full-ride.3',), {}),
    [("The basement is a lake now.", {}), ("But somebody parked a kayak down there.", {}), ("So the water lifts them up, through the hole,", {}), ("and into Gary's living room.", {}), ("Gary checks. Sixty-eight degrees.", {})],
    [("Then a coffin floats in.", {}), ("It's the dead guy.", {}), ("He was napping.", {}), ("And Gary says, Dad?", {})],
    [("It's Dad's building. All of it.", {}), ("And he wants somebody out.", {})],
    [("Tomorrow. A, kick out Gary. He lives in the kayak.", {}), ("Or B, keep Gary. But he joins the band.", {}), ("You decide.", {}), ("And every like and comment gives the band one dollar.", {})]]
WAS[7] = 313
