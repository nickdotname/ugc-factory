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
VOTE = {1: ('a show in the laundromat', 'Gary on the next song'), 2: ('a choir of twelve dogs', 'play Gary for the room'), 3: ('dogs sell the tickets', "invite Gary's mother")}
WAS = {2: 312}      # @close__quarters' count when the day opens ({m}); without an entry, one less than {n}
WAS[3] = 312

# The seats (Dylan, 2026-12-23): every @close__quarters follower is a seat at the band's last show, on day 30. From day 3 each episode has the
# hall: 1,000 clay chairs, one clay person for every real follower, and whoever is new since yesterday walks in. Words a line may use:
# {n} followers now, {m} yesterday, {empty} = 1,000 - n, {arrive} = who came or left since (true for none and for fewer, too), {w} and {l}
# = the winner's votes and the loser's. A day whose vote is still open is written twice, in BOTH; WON[day] = ('A' or 'B', its votes, the
# other's) makes it E[day]. Until then only stills can be drawn (show_video.py SONG 3A x.mp4 --frames auto).
FROM_SEATS = 3


def arrive(new):
    if new == 0: return 'Since yesterday, nobody new sat down.'
    if new == 1: return 'Since yesterday, one new person sat down.'
    if new == -1: return 'Since yesterday, one person got up and left.'
    return 'Since yesterday, %s.' % ('%d new people sat down' % new if new > 0 else '%d people got up and left' % -new)


_HALL = [
    [("This is Close Quarters.", dict(cam='two', cast=DUO('jam', 'jam'), stamp=('DAY 3', 'red', 0))),
     ("They have twenty-eight days to fill one thousand seats,", dict(cam='hall', prop='hall:{n}', stamp=('1,000 SEATS', 'yellow', 'one'))),
     ("or their landlord turns their practice room into a pickleball court.", dict(cam='court', prop='court:', cast=dict(gary=P('proud', -.75, .55, .3)), go=dict(gary=(.3, .55)), hold=.1))],
    [("Follow them, and a clay you gets a seat at the last show.", dict(cam='hallX', prop='hall:{n}', hold=.1)),
     ("{arrive}", dict(cam='hallX', prop='hall:{n}', walk=1, count=1.2, hold=.4)),
     ("And Gary counts the empty chairs. {empty}.", dict(cam='hallG', prop='hall:{n}', cast=dict(gary=P('tally', .55, 1.55, -.25)), stamp=('{empty} EMPTY', 'white', '{empty}'), hold=.25))]]
_LAST = [
    [("So that's day three.", dict(cam='two', cast=DUO('slump', 'slump'))),
     ("{n} seats filled. Negative seven hundred and seventy dollars. And a dozen dogs in the front row,", dict(cam='prop', prop='board:{n};SEATS FILLED;#3a8fe0|-$770;MONEY;#e8503a|12;DOGS;#5fae52', cues=['{n}', 'negative', 'dozen'])),
     ("who Gary says do not count.", dict(cam='hallD', prop='hall:{n};dogs', hold=.5))],
    [("Tomorrow, they get one move.", dict(cam='two', cast=DUO('talk', 'arms'))),
     ("A, let the dogs sell the tickets.", dict(cam='choirV', prop='choir:', vote='A')),
     ("Or B, invite Gary's mother.", dict(cam='garyV', set='plum', cast=dict(gary=P('freeze', 0)), vote='B')),
     ("You decide.", dict(cam='twoV', cast=DUO('point', 'hopeful'), vote='how', hold=1.1))]]
_COURT = lambda r, g: dict(red=P(r, -.72, .35, .35), gary=P(g, .55, .35, -.35))
BOTH = {3: {
    'A': _HALL + [
        [("You voted, {w} to {l}, for a choir of dogs.", dict(cam='choir', prop='choir:')),
         ("Dylan's plan is simple. Everybody follows a dog.", dict(cam='redX', cast=dict(red=P('idea', -.47, 0, .1)))),
         ("So they teach the dogs one song.", dict(cam='room', prop='pack:12', cast=_ROOM('talk', 'refuse', 'nod')))],
        [("And the dogs are perfect.", dict(cam='choir', prop='choir:', set='sea', move=(0, 0, -1.2))),
         ("Nobody barks. Nobody scratches.", dict(cam='garyX', set='sun', cast=dict(gary=P('glad', 0)))),
         ("And then the song starts.", dict(cam='two', set='coral', cast=DUO('point', 'hopeful')))],
        ('song', ('evil-close-quarters.1',), [
            (0, dict(cam='choir', prop='choir:', sing=1, move=(0, 0, -.6))),
            (1.5, dict(cam='propX', prop='dog:alert', sing=1)),
            (2.3, dict(cam='run', prop='run:', sing=1))]),
        [("There is one word in that line that dogs know.", dict(cam='two', cast=DUO('freeze', 'look'))),
         ("Play.", dict(cam='prop', prop='dog:alert', set='coral', stamp=('PLAY', 'yellow', 'play'), hold=.4))],
        [("Twelve dogs leave through one door.", dict(cam='run', prop='run:', set='coral')),
         ("And they come back with a ball each.", dict(cam='dogs', prop='dogs:balls', set='sun', hold=.2)),
         ("Gary's pickleballs. Every one he owns.", dict(cam='garyX', set='plum', cast=dict(gary=P('freeze', 0)), hold=.35))],
        [("And you cannot open a pickleball court without a ball.", dict(cam='court', prop='court:noball', cast=dict(gary=P('sulk', 0, .4)))),
         ("So the room is saved?", dict(cam='two', set='coral', cast=DUO('hopeful', 'hopeful'), hold=.1)),
         ("No.", dict(dm=[('s', '5:20 PM', -9), ('r', 'so the room is saved??', -9), ('l', 'no', 0)], hold=.35)),
         ("He bills them ten dollars a ball. For the drool.", dict(cam='prop', prop='ticket:DOG DROOL;$120', hold=.3))]] + _LAST,
    'B': _HALL + [
        [("You voted, {w} to {l}, to play Gary for the room.", dict(cam='courtW', prop='court:', cast=_COURT('proud', 'proud'), paddle=['red'])),
         ("Gary has played every day for thirty years.", dict(cam='garyX', set='plum', cast=dict(gary=P('proud', 0)), stamp=('30 YEARS', 'yellow', 'thirty'))),
         ("Dylan learned the rules in the elevator.", dict(cam='redX', cast=dict(red=P('freeze', -.47, 0, .1)), hold=.2))],
        [("But Nick remembers one thing.", dict(cam='blueX', cast=dict(blue=P('idea', .47, 0, -.1)))),
         ("When their song is on, Gary cannot stand still.", dict(cam='carW', prop='car:', cast=dict(gary=P('groove', 0, -.12)))),
         ("So Nick brings a speaker.", dict(cam='prop', prop='speaker:'))],
        ('song', ('subway-maintenance.2',), [
            (0, dict(cam='courtW', prop='court:', cast=_COURT('proud', 'groove'), paddle=['red'], rally=1, sing=1)),
            (1.3, dict(cam='garyX', set='coral', cast=dict(gary=P('groove', 0)), sing=1)),
            (2.3, dict(cam='courtW', prop='court:', cast=_COURT('jam', 'groove'), paddle=['red'], rally=1, sing=1))]),
        [("Gary dances. Dylan scores.", dict(cam='courtW', prop='court:', set='coral', cast=_COURT('proud', 'groove'), paddle=['red'], rally=1)),
         ("Ten to nothing. One more point, and the room is theirs.", dict(cam='prop', prop='board:10;THE BAND;#e8503a|0;GARY;#3a8fe0', cues=['ten', 'nothing']))],
        [("And then the dogs show up.", dict(cam='run', prop='run:')),
         ("They love Gary. So they play for Gary.", dict(cam='courtW', prop='court:dogs', cast=_COURT('freeze', 'glad'), paddle=['red'], rally=2)),
         ("Twelve dogs. Twelve points.", dict(cam='prop', prop='board:10;THE BAND;#e8503a|12;GARY;#5fae52', cues=[-9, 'points'], hold=.3))],
        [("So Gary wins the room.", dict(cam='garyX', set='plum', cast=dict(gary=P('proud', 0)))),
         ("Which he already owned.", dict(cam='two', set='coral', cast=DUO('freeze', 'look'), hold=.45)),
         ("So the seats still decide.", dict(cam='hall', prop='hall:{n}')),
         ("And he bills them for the court. Ten dollars a dog.", dict(cam='prop', prop='ticket:COURT TIME;$120', hold=.3))]] + _LAST}}
WON = {}      # 3: ('A', 5, 2) once somebody has read the comments
for _d, _w in WON.items(): E[_d] = BOTH[_d][_w[0]]
CAPTION = {3: """Follow @close__quarters and a clay you gets a seat at the last show. {n} of 1,000 are filled. 28 days left, or Gary turns their practice room into a pickleball court.

Day 3. You pick tomorrow:
A) let the dogs sell the tickets
B) invite Gary's mother
Most votes in the comments wins.

🎧 {name} by @close__quarters, off EDUCATION #claymation #bandlife #animation #indiemusic #psychedelichiphop"""}      # {name}: post_file.py fills it
