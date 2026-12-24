"""The second show, for @retro.vibes.arcade: STUCK IN LEVEL ONE. Two guys (red Santa hat, blue elf hat; no names on this page) are stuck in a video
game from 1998 that nobody has ever finished. Thirty levels, one an episode. Three lives; lose them all and it is back to level one. The
cheat codes are songs: play the right one and the level does what the song says. Viewers pick the next move, A or B, in the comments.

What it takes from the clay show (studio/show/episodes.py) is the craft: who / how long / or else in the first two lines, every sentence
its own picture, a plan that goes wrong, a turn nobody saw, a scoreboard, a choice. Not its plot, its people, its voice or its look. The
narrator is somebody in the story: the woman on the game's help line, bored since 1998, paid by the minute. The phone bill is the running joke.

Each episode has to work for somebody who has seen none of the others, so the first three lines say it all again.

An episode is paragraphs, each read in one breath: [(words, shot), ...]. shot: at (a place of the level's page,
studio/animkit/skills/quest/<level>.js), hold (seconds after), cues (words the picture waits for), stamp (text, word it lands on),
fx [(sound of studio/sfx.py, word or seconds, gain)], life (lives from this shot's first cue on), vote. The song's paragraph is
('song', moment of studio/punchlines.json, shot). `bill` = minutes on the phone at the end, at $2.99.

THE SECRET (do not give it away before level six): nobody ever finished the game because nobody ever finished MAKING it."""
LEVELS, RATE = 30, 2.99
E = {1: dict(level='lava', title='THE FLOOR IS LAVA', lives=3, minutes=47, song='fixation', script=[
    [("Two guys are stuck in a video game from 1998 that nobody has ever finished.", dict(at='open', stamp=('NOBODY HAS EVER\nFINISHED THIS GAME', 0), fx=[('whoosh', 0, .6)])),
     ("They get three lives. Lose them all, and they start over from level one.", dict(at='lives', cues=['three', 'lose', 'start'], fx=[('blip', 'three', .8), ('error', 'lose', .7)]))],
    [("I work the help line. They are my first call since 1998.", dict(at='desk', cues=['first'], fx=[('click', .1, .7)], hold=.15))],
    [("Level one. The floor is lava.", dict(at='level', stamp=('LEVEL 1', 'level'), cues=['floor'], fx=[('select', 'level', .8)])),
     ("I tell them to press the jump button.", dict(at='jumpkey', cues=['jump'], fx=[('select', 'jump', .8)])),
     ("There is no button. They're in the game.", dict(at='hands', cues=['in'], hold=.25))],
    [("So the red one just jumps.", dict(at='leap', cues=['jumps'], fx=[('whoosh', 'jumps', .9)], hold=.75)),
     ("Two lives.", dict(at='respawn', cues=['two'], life=2, fx=[('error', 0, .8)], hold=.25))],
    [("But in this game, the cheat codes are songs.", dict(at='boombox', cues=['songs'], fx=[('thud', 'songs', .7)])),
     ("So they play a cold one.", dict(at='press', cues=['cold'], fx=[('click', 'cold', 1)], hold=.05))],
    ('song', 'fixation.2', dict(at='freeze', cues=['freezing'], fx=[('crack', 'freezing', .5)])),
    [("The lava freezes.", dict(at='frozen', fx=[('chime', .1, .5)])),
     ("They walk straight to the door. Nobody has ever made it this far.", dict(at='walk', cues=['nobody'])),
     ("This is level one.", dict(at='door', hold=.45))],
    [("But somebody was in that lava.", dict(at='bulge', cues=['somebody'], fx=[('crack', 'somebody', .9), ('boom', 'lava', .8)])),
     ("He was taking a bath.", dict(at='bath', cues=['bath'], fx=[('boing', 'bath', .8)], hold=.75))],
    [("Now he's stuck, he's furious, and he's wearing the only key.", dict(at='key', cues=['stuck', 'furious', 'key'], fx=[('thud', 'stuck', .8), ('boom', 'furious', .7), ('ding', 'key', .9)], hold=.15))],
    [("So. Zero levels. Two lives. And a hundred and forty dollar phone bill.", dict(at='score', cues=['zero', 'two', 'hundred'], fx=[('blip', 'zero', .8), ('blip', 'two', .8), ('ding', 'hundred', .9)], hold=.1))],
    [("The ice melts tomorrow.", dict(at='melt', fx=[('pop', .2, .8)])),
     ("A, bring him a towel.", dict(at='towel', vote='A', fx=[('select', 0, .7)])),
     ("Or B, steal the key.", dict(at='steal', vote='B', fx=[('select', 0, .7)]))],
    [("Vote in the comments. I'm paid by the minute.", dict(at='paid', cues=['paid'], fx=[('ding', 'minute', .7)], hold=.8))]],
    vote=('bring him a towel', 'steal the key'))}
# Where the series can go. The vote decides the first one; the song of a level is a line whose words are what happens.
NEXT = {
    2: "A: the towel is the first nice thing anybody has done for him since 1998; he cries, and lava tears melt the ice they stand on. B: the key is also the bath plug, and the whole level goes down the drain, them first.",
    3: "A giant boulder chases them, as in every game. They play the line \"I ain't pushing up this boulder by tonight\" and the boulder agrees: it quits, and now it follows them around asking what to do with its life.",
    4: "A haunted house with 400 ghosts. \"Make new friends\" works on all 400; the door says 2 PLAYERS MAX, and nobody wants to be the one who tells them.",
    5: "A boss who has never missed. \"You better not miss\": he misses, for the first time, and hits the phone line. The help line is gone, and the rest of the level has no narrator.",
    6: "The door opens on nothing: grey, no floor, a sign that says TEXTURE GOES HERE. Nobody ever finished the game because nobody finished making it, and the woman on the help line knows whose desk it was left on."}
# The two scripts that lost to episode 1 (2026-12-23), one line each: a boulder chase won by making the boulder quit (now level 3), and a boss who
# explains his plan for forty minutes until \"talk so much they call me Mr. Yap\" hurts his feelings (needs a boss we already know).
CAPTION = {1: """Two guys are stuck in a 1998 video game nobody has ever finished. Level 1 of 30. Two lives left.

You pick what happens next, in the comments:
A) bring him a towel
B) steal the key

🎧 {name} by @close__quarters, off EDUCATION #retrogaming #90sgames #lowpoly #animation #indiemusic"""}
