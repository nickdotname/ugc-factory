"""SIX HOURS, the daily story of @psychedelic.station (2026-12-23, a sample: nothing is live). Plot, in Dylan's words "I love the plot":
"This trip was supposed to last six hours. It's day four." A man drank the wrong tea at his grandma's funeral and never came back down.
Every day the world is normal except for ONE thing. Two doors out; viewers choose, A or B, in the comments (the only thing ever asked of
them). The song is the same in every world: it is how he knows he is still him, and nothing opens until it plays.

He tells it himself: calm, a little too honest, never surprised. Rules for a new episode:
- line 1 is always "This trip was supposed to last six hours. It's day N." and line 2 the tea, so a stranger is never lost;
- one wrong thing, already in the picture on frame 0; two quick jokes of what it does; a plan; the plan turns on HIM; something new is
  learned about the tea; the song changes the room; two doors, each a sight you want to walk into; a last line about himself;
- "the wrong tea", never a drug, a brand, a dose, how it was made or that it was fun. He wants to go home;
- the song's own words are heard once, in the clear. It is the same song every day: Won't Be the Same Again.
Day N is hour 24 * (N - 1) + 7: the chip at the top says HOUR 79 OF 6.

An episode: paragraphs of (words, shot); a shot is a function in studio/sixhours/dayN.py, or (name, dict of extras): hold = silence after
it, seconds. ('song', first second, last second, shot) is the song alone, those seconds of the master."""
SONG = 'wont-be-the-same-again'
E = {4: [
    [("This trip was supposed to last six hours.", 'bus'),
     ("It's day four.", ('four', dict(hold=.12)))],
    [("I drank the wrong tea at my grandma's funeral,", 'funeral'),
     ("and I never came back down.", ('teacup', dict(hold=.1)))],
    [("Every morning, one thing in the world is wrong.", 'bed'),
     ("Today, it's the hands.", ('hands', dict(hold=.15)))],
    [("This man says he's fine.", 'fine'),
     ("His hands say he cried in the car.", ('car', dict(hold=.2)))],
    [("This lady says she loves the haircut.", 'haircut'),
     ("Her hands are calling a lawyer.", ('lawyer', dict(hold=.2)))],
    [("Hands can't lie. So I ask them the way home.", 'ask'),
     ("They all point at my pockets.", ('point', dict(hold=.45)))],
    [("My own hands have been in there all day.", 'pockets'),
     ("So I take them out.", ('out', dict(hold=.1))),
     ("And the left one says, we switched the cups.", ('cups', dict(hold=.4)))],
    [("That tea wasn't mine.", 'tag'),
     ("It was poured for grandma.", ('chair', dict(hold=.45)))],
    [("And then the song comes on.", ('radio', dict(hold=.05)))],
    ('song', 44.70, 48.40, 'grow'),
    [("It's in every world. It's called Won't Be the Same Again,", 'garden'),
     ("and it's the only thing that's the same.", 'tap'),
     ("My hands still know it. So I'm still me.", ('still', dict(hold=.15)))],
    [("And when it plays, two doors open.", 'doors'),
     ("A. It's raining in there. Indoors.", ('rain', dict(hold=.1))),
     ("B. Everyone's clapping, and they know my name.", ('clap', dict(hold=.1))),
     ("You pick. I don't trust my hands.", ('pick', dict(hold=1.3)))]]}

# What wins the vote is the next day. Each is one wrong thing, and what he learns about the tea.
NEXT = {
    5: "A: the weather happens indoors and everyone is very polite about it; the one dry spot in the house is exactly the shape of grandma's chair.",
    '5b': "B: he is in the audience of a play about his own life; they are ahead of him, and they stop clapping one scene before he does.",
    6: "Everybody is a day older than yesterday except him; the birthday cake has his name on it and no number.",
    7: "Nobody has a face until you say their name, and the only name he can't remember belongs to whoever poured the tea.",
    8: "Grandma is there, pouring. She says he's the one who died, and she's been looking for him for a week.",
    9: "Everything is normal. Nothing at all is wrong, all day, and then the song doesn't play.",
}
CAPTION = {4: "day four. the hands know something.\nA or B? he goes where you send him."}


def hour(day): return 24 * (day - 1) + 7
def lines(day): return [[l for l, _ in p] for p in E[day] if p[0] != 'song']
