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
(walks there during the shot), move (the camera travels this far during it), pink / nohat / paddle (who). `wash` in a cast is the
washing machine. The song's shot may be a list [(seconds after the first word, shot), ...]."""
GOAL, DAYS = 1000, 30
P = lambda act, x, z=0, yaw=0: (act, x, z, yaw)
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
# Day 2 (2026-12-23). OPEN2: three openings, the one that is true about the votes is used.
# Second look: Dylan's hat goes into the basket with Gary's whites, and he is bareheaded from then on; nobody says so until the end.
_BARE = dict(nohat=['red'])
_GIG = lambda r, b, w: dict(red=P(r, -.80, .55, .22), blue=P(b, .80, .55, -.22), wash=P(w, 0, -.2))
_LAUN = dict(cam='gig', prop='gig:', cast=_GIG('hopeful', 'talk', 'still'))
OPEN2 = {
    'said': [("Yesterday, one person voted.", dict(cam='prop', prop='ballot:', cues=['person'], stamp=('1 VOTE', 'yellow', 'one'))),
             ("One.", dict(cam='two', set='coral', cast=DUO('freeze', 'freeze'), hold=.25)),
             ("They said laundromat.", dict(_LAUN, go=dict(red=(-.80, .55), blue=(.80, .55)), hold=.1))],
    'none': [("Yesterday, nobody voted.", dict(cam='prop', prop='ballot:', stamp=('0 VOTES', 'yellow', 'nobody'))),
             ("So Dylan voted.", dict(cam='redX', cast=dict(red=P('idea', -.47, 0, .1)))),
             ("He picked the laundromat.", dict(_LAUN, hold=.1))],
    'plain': [("Today's move: a show in the laundromat downstairs.", dict(_LAUN, hold=.1))]}
E[2] = [
    [("This is Close Quarters.", dict(cam='two', cast=DUO('jam', 'jam'), stamp=('DAY 2', 'red', 0))),
     ("They have twenty-nine days to hit a thousand followers,", dict(cam='two', cast=DUO('hopeful', 'hopeful'), set='coral', stamp=('29 DAYS', 'yellow', 'twenty'))),
     ("or Gary turns their practice room into a pickleball court.", dict(cam='court', prop='court:', cast=dict(gary=P('proud', -.9, .55, .3)), go=dict(gary=(.35, .55)), hold=.12))],
    OPEN2['plain'],
    [("But there's one rule. No laundry, no band.", dict(cam='prop', prop='sign:NO LAUNDRY;NO BAND')),
     ("A wash costs a quarter.", dict(cam='prop', prop='quarter:', hold=.05)),
     ("And they have negative fifty dollars.", dict(cam='two', set='coral', cast=DUO('shrug', 'slump'), stamp=('-$50', 'red', 'negative'), hold=.1))],
    [("So they borrow a quarter from Gary.", dict(cam='garyX', set='plum', cast=dict(gary=P('proud', 0)), coin='gary')),
     ("And Gary says fine. If they wash his pickleball whites.", dict(cam='prop', prop='basket:', cues=['fine', 'wash', 'whites'], hold=.2))],
    [("So they set up between the washing machines.", dict(cam='gig', prop='gig:', cast=_GIG('jam', 'jam', 'still'), **_BARE)),
     ("And the whole crowd is one very slow dog.", dict(cam='prop', prop='dog:', set='sun', stamp=('1 DOG', 'yellow', 'one'), hold=.3))],
    ('song', ('silver-and-gold.2',), [
        (0, dict(cam='gig', prop='gig:', cast=_GIG('jam', 'jam', 'still'), move=(0, 0, -.9), sing=1, **_BARE)),
        (2.1, dict(cam='gigX', prop='gig:', cast=_GIG('jam', 'jam', 'wake'), sing=1, **_BARE)),
        (4.3, dict(cam='gig', prop='gig:', cast=_GIG('look', 'look', 'rock'), sing=1, **_BARE)),
        (6.4, dict(cam='gigX', prop='gig:', cast=_GIG('jam', 'jam', 'hop'), sing=1, **_BARE))]),
    [("The dog falls asleep.", dict(cam='prop', prop='dog:asleep', set='sun')),
     ("But one of the washing machines cannot stop dancing.", dict(cam='gig', prop='gig:', cast=_GIG('freeze', 'freeze', 'hop'), look=dict(red=[1, -.2], blue=[-1, -.2]), go=dict(wash=(0, .75)), **_BARE))],
    [("It dances out the door,", dict(cam='street', prop='street:', cast=dict(wash=P('walk', -1.5, .5, .35)), go=dict(wash=(-.1, .5)))),
     ("down the street,", dict(cam='street', prop='street:', set='coral', cast=dict(wash=P('walk', -.5, .5, .35), red=P('run', -1.75, .1, .8), blue=P('run', -2.5, .3, .8)), go=dict(wash=(.8, .5), red=(-.55, .1), blue=(-1.1, .3)), **_BARE)),
     ("and gets on the bus.", dict(cam='bus', prop='bus:', hold=.45))],
    [("With all of Gary's clothes inside.", dict(cam='garyX', set='sea', cast=dict(gary=P('freeze', 0)), hold=.4))],
    [("They catch it nine stops later.", dict(cam='stop', prop='stop:', cast=dict(red=P('grab', -.62, .35, .75), blue=P('grab', .62, .35, -.75), wash=P('rock', 0, .1)), stamp=('9 STOPS', 'yellow', 'nine'), **_BARE)),
     ("The good news is, the clothes are clean.", dict(cam='blueX', cast=dict(blue=P('hopeful', .47, 0, -.1)))),
     ("The bad news is, Dylan's hat was in there too.", dict(cam='redX', set='plum', cast=dict(red=P('freeze', -.47, 0, .1)), hold=.4, **_BARE))],
    [("So now Gary is pink.", dict(cam='gary', set='sea', cast=dict(gary=P('blank', 0)), pink=1, stamp=('PINK', 'pink', 'pink'), hold=.6))],
    [("He looks in the mirror for twenty minutes.", dict(cam='mirror', prop='mirror:', cast=dict(gary=P('preen', 0, -.1)), pink=1, hold=.2)),
     ("And then, finally, he texts them.", dict(dm=[('s', '9:12 PM', -9), ('r', 'gary we can explain', -9), ('l', '...', 'finally')], hold=.35)),
     ("I look fast.", dict(dm=[('s', '9:12 PM', -9), ('r', 'gary we can explain', -9), ('l', 'i look fast', 0)], hold=.45))],
    [("Fast enough to save the room?", dict(cam='two', cast=DUO('hopeful', 'hopeful'), set='coral', hold=.1, **_BARE)),
     ("No.", dict(dm=[('s', '9:12 PM', -9), ('l', 'i look fast', -9), ('r', 'so can we keep the room??', -9), ('l', 'no', 0)], hold=.35)),
     ("And he wants his quarter back.", dict(cam='garyX', set='plum', cast=dict(gary=P('demand', 0)), pink=1, hold=.3))],
    [("So that's day two.", dict(cam='two', cast=DUO('slump', 'slump'), **_BARE)),
     ("Still {n} followers. Negative fifty dollars and twenty-five cents. And one new fan,", dict(cam='prop', prop='board:{n};FOLLOWERS;#3a8fe0|-$50.25;MONEY;#e8503a|1;NEW FAN;#5fae52', cues=['{n}', 'negative', 'one'])),
     ("who is a washing machine.", dict(cam='two', set='sea', cast=dict(red=P('look', -.78, 0, .2), blue=P('look', .78, 0, -.2), wash=P('hop', 0, .15)), hold=.5, **_BARE))],
    [("Tomorrow, they get one move.", dict(cam='two', cast=DUO('talk', 'arms'), **_BARE)),
     ("A, play Gary at pickleball. Winner keeps the room.", dict(cam='courtV', prop='court:', cast=dict(red=P('proud', -.72, .35, .5), gary=P('proud', .72, .35, -.5)), pink=1, paddle=['red'], vote='A', **_BARE)),
     ("Or B, make the washing machine the new drummer.", dict(cam='drumV', set='plum', cast=dict(wash=P('drum', 0, -.15)), vote='B')),
     ("You decide.", dict(cam='twoV', cast=DUO('point', 'hopeful'), vote='how', hold=1.1, **_BARE))]]
VOTE = {1: ('a show in the laundromat', 'Gary on the next song'), 2: ('play Gary for the room', 'the washing machine on drums')}
WAS = {2: 312}      # @close__quarters' count when the day opens ({m}); without an entry, one less than {n}
