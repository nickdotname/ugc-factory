"""The Loose Change's show (@the.loose.change, 2026-12-21): Red (Dylan) and Blue (Nick) have 30 days to get
@close__quarters from its real follower count to 1,000 (posted on @the.loose.change; the numbers are the band's page's, Dylan 2026-12-21), and the viewers choose what they do next, A or B, in the poll or the comments.

After @helpveil (a rapper's 30-day story, 5-45K views an episode on a new page): the deadline, the day counter, the vote and
the song as part of the plot are his structure; the characters, the jokes, the room and the look are ours.

What is true and stays true: the follower count on screen is @close__quarters' own on the day of the render ({n}); a vote is
counted before the next episode is written, and the episode does what won. Nothing else on screen claims to be a real number.

A line: (who, words, shot, red's act, blue's act, {extras}). shot: red | blue | redX | blueX | two | prop. extras: prop
(show.html PROPS), stamp (text, colour) landing on the line, hold (seconds of nothing after it). ('song', moment ids): the band plays."""
GOAL, DAYS = 1000, 30
E = {1: dict(
    title='day 1', lines=[
        ('red', "We have thirty days to save this band.", 'two', 'talk', 'hopeful', dict(stamp=('30 DAYS', 'red'))),
        ('red', "This is our band. Three hundred and something followers.", 'prop', 'talk', 'blank', dict(prop='page:{n}')),
        ('blue', "Two of them are us.", 'blue', 'blank', 'arms', {}),
        ('red', "In thirty days, we need a thousand.", 'red', 'point', 'blank', dict(stamp=('1,000', 'yellow'))),
        ('blue', "Or what?", 'blueX', 'blank', 'look', {}),
        ('red', "Or... we sell the drums.", 'redX', 'talk', 'freeze', dict(hold=.55)),
        ('blue', "My drums?", 'blueX', 'blank', 'freeze', dict(stamp=('MY DRUMS??', 'yellow'), wear='blue:drum')),
        ('red', "They're the only thing we own.", 'two', 'shrug', 'slump', dict(wear='blue:drum')),
        ('red', "So here's what we're trying to save.", 'red', 'nod', 'blank', dict(tight=True)),
        ('song', ('talk.1', 'talk.2'), 'red'),
        ('red', "Okay. We have eleven dollars.", 'prop', 'talk', 'blank', dict(prop='money:', stamp=('$11', 'green'))),
        ('red', "I say we buy a billboard.", 'red', 'hopeful', 'blank', {}),
        ('blue', "That's a popsicle stick.", 'prop', 'blank', 'arms', dict(prop='billboard:', stamp=('ACTUAL SIZE', 'yellow'))),
        ('blue', "I say we play a show. At the laundromat.", 'prop', 'blank', 'hopeful', dict(prop='laundromat:')),
        ('red', "For who?", 'redX', 'look', 'blank', {}),
        ('blue', "Whoever's pants are in there.", 'blue', 'blank', 'shrug', {}),
        ('red', "So you decide. A, the billboard. Or B, the laundromat.", 'twoV', 'talk', 'hopeful', dict(vote=('a very small billboard', 'a laundromat show'))),
        ('red', "Most votes wins, and we actually do it. Tomorrow.", 'twoV', 'nod', 'nod', {}),
        ('blue', "Please pick B.", 'blueX', 'blank', 'hopeful', dict(hold=1.3))])}
