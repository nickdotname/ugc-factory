"""The stories of the `tale` style (studio/tale_video.py), one world each: its medium, its cast, its lines.

A line is (who, words, the silence after it in seconds). The silences are the timing of the joke: change them freely, they cost nothing.
Changing WORDS means buying that voice's part again (studio/tale/read.py on a runner). `cards` has no voice at all: its title cards talk.
Who the voices are: VOICES, names in studio/cast.py. Every story has its own cast, on purpose: the page's stories used to share one."""

VOICES = {
    'guide': dict(guide='HOLLIS', woman='SORREL'),
    'aisle': dict(ranger='SAWYER'),
    'foxes': dict(narrator='MATTHEW'),
    'safety': dict(crew='CHRIS'),
    'socks': dict(host='ED', dennis='WARREN'),
}
MOOD = {'guide': 'plain', 'aisle': 'plain', 'foxes': 'plain', 'safety': 'plain', 'socks': 'plain'}

S = {
    # a museum's audio guide; oil paint, white walls, vermilion. The paint leaks. The last exhibit is you.
    'guide': [
        ('guide', 'Number twelve. Woman with a pear. Notice how her eyes follow you.', .35),
        ('woman', "I'm not looking at him. I'm looking at what's behind him.", .7),
        ('guide', "Please don't turn around. Number thirteen. The sea. It was smaller this morning.", 1.5),
        ('woman', 'He leaned in. They always lean in.', .8),
        ('guide', "Number fourteen. Man with headphones. Notice how calm he is. He still thinks he's visiting.", 1.3),
        ('guide', 'The museum is now closed.', .7),
        ('woman', 'Goodnight, fourteen.', 1.6)],
    # a nature film about a man in a supermarket; three-ink print. The inks come apart, and so does he.
    'aisle': [
        ('ranger', 'Aisle nine. The adult male has come for milk.', .4),
        ('ranger', 'He has been here for forty minutes.', .7),
        ('ranger', 'Danger. Someone from his old school. He freezes. He reads a label.', .55),
        ('ranger', 'So does the other one.', .9),
        ('ranger', 'And now, the cereal. Too many to choose from. So he does what they all do here. He divides.', 1.5),
        ('ranger', 'One of him gets married. One moves to Portugal. One buys the cornflakes.', 1.0),
        ('ranger', 'None of them got the milk.', 1.7)],
    # a counting book for bedtime; flat ochre and olive. Everything you thought was a place turns out to be a fox.
    'foxes': [
        ('narrator', 'One fox went to bed.', .55),
        ('narrator', 'Two foxes were warmer.', .55),
        ('narrator', 'Three foxes was plenty.', .7),
        ('narrator', 'But the smallest one counted four.', 1.0),
        ('narrator', 'The fourth fox was the blanket.', 1.1),
        ('narrator', 'The fifth fox was the hill.', 1.3),
        ('narrator', 'And the sixth was so big, and so dark, that everyone had always called it the night.', 1.5),
        ('narrator', 'Goodnight, said the smallest one.', .9),
        ('narrator', 'And the night lay down.', 2.0)],
    # the safety card in the seat pocket; line drawings on laminate. Somebody finally asks where the exits go.
    'safety': [
        ('crew', 'Please take a moment to look at the card. The card will take a moment to look at you.', .5),
        ('crew', 'If the masks come down, put yours on first. Then help the person beside you. That is also you.', .7),
        ('crew', 'The exits are here, here, and here. In fifty years, nobody has asked where they go.', .8),
        ('crew', 'One man did.', 4.6),
        ('crew', 'We will be landing shortly.', .6),
        ('crew', 'We have been landing shortly since nineteen seventy-four.', 1.7)],
    # a talk show for two socks; wool, buttons, a tomato curtain. One of them has noticed the hand.
    'socks': [
        ('host', "We're back with Dennis. Dennis, in the break you said you found something.", .35),
        ('dennis', "There's a hand in me, Carl.", .8),
        ('host', "There's a hand in all of us, Dennis. That's called confidence.", .4),
        ('dennis', "It has five fingers. It's doing the talking.", .75),
        ('host', 'Well. Ask it what it wants.', 1.5),
        ('dennis', "It wants to know who's moving it.", 3.4),
        ('host', "We'll be right back.", 1.8)],
}
NAMES = ['guide', 'aisle', 'cards', 'foxes', 'safety', 'socks']
