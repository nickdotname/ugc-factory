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
    'theatre': dict(hero='LAWRENCE', prompter='HOLLIS'),
    'bus': dict(speaker='CHRIS', man='WARREN', kid='SORREL'),
    'hands': dict(dad='DREW'),
    'weather': dict(forecaster='JESSE'),
    'cave': dict(elder='HOLLIS'),
    'xray': dict(officer='ED', man='MATTHEW'),
}
PITCH = {('bus', 'kid'): 1.24}                      # there is no child in the cast: a warm voice, played a little faster and higher
MOOD = {}                                           # a mood of studio/eleven.py for one story; 'plain' when it is not named here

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
    # a toy theatre of cut card, sticks and all; blush, berry, sage. The hero has forgotten his words. So has whoever has the book.
    'theatre': [
        ('hero', 'My love! I have crossed the sea to... Line?', .45),
        ('prompter', 'To tell you something.', .35),
        ('hero', 'To tell you something! Line?', .5),
        ('prompter', 'I was never a prince.', .9),
        ('hero', "That's not in the play.", .5),
        ('prompter', "That's not in the play, he says, and looks up.", 1.2),
        ('hero', "Who's there?", .6),
        ('prompter', "Who's there, he asks. And nobody answers, because...", 1.7),
        ('prompter', 'Line?', 2.6)],
    # a bus ride in plasticine; lemon, powder blue, pink. It stops everywhere you have been.
    'bus': [
        ('speaker', 'Next stop. Market Street.', .5),
        ('speaker', "Next stop. The thing you said at your sister's wedding.", 1.1),
        ('man', 'Can we skip that one?', .45),
        ('speaker', 'This bus stops everywhere.', 1.9),
        ('kid', 'Excuse me. Are you me?', .7),
        ('man', 'Yes. At forty.', .7),
        ('kid', 'Do we go to space?', 1.0),
        ('man', 'We have a bus pass.', .9),
        ('kid', 'Wow.', 3.0)],
    # hand shadows on a bedroom wall; lamplight and umber. The third one is not his.
    'hands': [
        ('dad', 'This is a rabbit.', .7),
        ('dad', 'This is a dog.', .8),
        ('dad', 'This is a bird.', 1.0),
        ('dad', "I'm not doing that one.", 1.7),
        ('dad', "Hang on. It's making something.", 1.6),
        ('dad', "It's making me.", 1.4),
        ('dad', "That's actually really good.", 2.0)],
    # a weather board with magnets; mint, lemon, white enamel. The country is one man.
    'weather': [
        ('forecaster', 'Good evening. Here is the weather for Greg.', .5),
        ('forecaster', 'A band of doubt, moving in from the left.', .8),
        ('forecaster', 'Bright spells around lunch.', .7),
        ('forecaster', 'And over here, a girl on a bicycle. She has been stationary since nineteen ninety-eight.', 1.0),
        ('forecaster', 'Tonight it clears, and Greg can see for miles.', 2.0),
        ('forecaster', 'Tomorrow, much the same.', .7),
        ('forecaster', "But he'll notice a bird.", 2.2)],
    # red earth and charcoal on a cave wall, by firelight. Whatever they draw, comes.
    'cave': [
        ('elder', 'We drew a deer. The deer came.', .8),
        ('elder', 'We drew the rain. The rain came.', .9),
        ('elder', 'Gruk drew himself with more hair.', .8),
        ('elder', 'We are all very happy for Gruk.', .9),
        ('elder', 'Then we drew somebody far away, looking at this wall.', 2.6),
        ('elder', 'You came.', 2.4)],
    # a bag on the airport's screen; white, amber, steel. The scanner sees what is really in it.
    'xray': [
        ('officer', 'Laptop. Shoes. Is this your bag, sir?', .4),
        ('man', 'Yes.', .5),
        ('officer', "There's some dread in here.", .6),
        ('man', 'Is that all right?', .5),
        ('officer', "Under a hundred millilitres. That's fine.", .8),
        ('officer', "What's this?", .5),
        ('man', "That's a summer.", .9),
        ('officer', "It's still running.", 2.3),
        ('officer', 'Did you pack this bag yourself?', .9),
        ('man', 'My mother helped.', 2.4)],
}
NAMES = ['guide', 'aisle', 'cards', 'foxes', 'safety', 'socks', 'theatre', 'bus', 'hands', 'weather', 'cave', 'xray']
