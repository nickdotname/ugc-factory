"""Seeded specs for the vendored animation templates (studio/animkit/skills, MIT, from artemnovitckii/
claude-animation-skills): our own words, colours and places, so every night's videos differ. No game names or marks:
the PS2-style title is never "MISSION PASSED" and the life-sim crystal is hidden (sims template, SPEC.gem)."""
import random

PS2_TITLE = ['LEVEL CLEARED', 'CHASE COMPLETE', 'JOB DONE', 'YOU ESCAPED', 'HEAT LOST', 'NOT TODAY', 'STUNT BONUS',
             'NEW RECORD', 'CLEAN GETAWAY', 'RESPECT +100']
PS2_SUB = ['home before bingo', 'the casserole survived', 'made it to church', 'back for wheel of fortune',
           'groceries still cold', "didn't spill the soup", 'early bird special secured', 'pharmacy closes at 6',
           'the grandkids never knew', 'she still has it', 'the pie is still warm', 'library books returned',
           'made her hair appointment', 'beat the 4pm dinner rush']
PS2_PROMPT = ['Press ✕ to drift', 'Hold ○ to floor it', 'Press △ to honk', 'Press □ to knit', 'Hold ✕ to e-brake',
              'Press ○ to call Gramps', 'Hold △ for coupons']
PS2_PLATE = ['NANA', 'GRAMS', 'MEEMAW', 'BINGO', 'OMA', 'NONNA', 'GIGI', 'GRANNY']
PS2_CAR = ['#d8c49a', '#9fb7c9', '#b54a3c', '#6f8a6a', '#e6e1d3', '#7a5c8e', '#c9a24a']
PS2_CARDIGAN = ['#e0568c', '#5aa0d8', '#e8a23a', '#8cc152', '#b07ad8', '#e05a4a']

SIMS_LINES = [('New skill: Cooking', 'level 0'), ('Toast attempt #4', 'still no toast'), ('Mood: Inspired', 'kitchen: on fire'),
              ('Breakfast unlocked', 'fire also unlocked'), ('Chef mode: ON', 'smoke alarm: ON'), ('Hunger restored', 'by absolutely nothing'),
              ('Cooking +1', 'kitchen -1'), ('Wants: breakfast', 'gets: a fire'), ('Fun +10', 'house -10'),
              ('Life skill: Toast', 'failed successfully')]
SIMS_NEEDS = [['Hunger', 'Fun', 'Comfort', 'Energy'], ['Hunger', 'Hygiene', 'Social', 'Energy'], ['Hunger', 'Fun', 'Room', 'Sleep']]
SIMS_PAPER = ['teal', 'mustard', 'rose', 'sky']
SIMS_SHIRT = ['#6a5136', '#2f5d8a', '#8a2f3c', '#3c7a4a', '#d8b45a', '#5a3c7a', '#e07a3a']

# "moments" (studio/animkit/skills/sims/moment.html): the Sim at home, a game message, then the camera dives in
TRIP_LINES = [('You take a huge hit', 'off to the DMT realm'), ('Fun +1000', 'reality: loading...'), ('Third eye: OPEN', 'please do not disturb'),
              ('You close your eyes', 'and the room melts'), ('You hear colours', 'Fun: maxed out'), ('Reality -50', 'vibes +500'),
              ('The walls breathe', 'just a little'), ('Leaving the body', 'back in 3 minutes'), ('Mind: expanding', 'please wait...'),
              ('Ego: deleted', 'vibes: immaculate')]
MEMORY_LINES = [("You're 9 again", 'summer break, 2004'), ('Memory unlocked', 'the first save file'), ('Saturday morning', 'cartoons, then this'),
                ('Your old bedroom', 'the TV still warm'), ('Nostalgia +100', "it's 2003 again"), ("Mom's calling you", 'five more minutes'),
                ('Back in 2005', 'no homework, all games'), ('The game you loved', 'the music you forgot')]
HOME_OBJECTIVE = ['OBJECTIVE: get home before the streetlights come on', 'OBJECTIVE: be home in time for dinner',
                  'OBJECTIVE: make it home before mom calls you in', 'OBJECTIVE: get home before your show starts',
                  'OBJECTIVE: get home before it gets dark']
HOME_TITLE = ['HOME IN TIME', 'JUST MADE IT', 'SAFE AT HOME', 'CURFEW BEATEN', 'DINNER TIME', 'LEVEL COMPLETE']
HOME_SUB = ['mom made pizza bagels', 'the cartoons are still on', 'your save file is safe', 'it smells like dinner',
            'summer 2004 never ended', 'five more minutes, please', 'the ice cream truck passed', 'no homework tonight']
HOME_SHIRT = ['#d84a3a', '#3a7ad8', '#e8b83a', '#4aa86a', '#8a4ad8', '#e87a3a']
# where the trip happens: the game message, and what the narrator says (setup, then the absurd moment at 3.1 s)
TRIP_PLACES = {
    'home': (None, ["you're tripping alone in your living room.", 'and the walls just started breathing.']),
    'funeral': ([('You take a huge hit', "at grandma's funeral"), ('Mood: Inappropriate', 'grandma: awake?'), ('Respect -100', 'vibes +100')],
                ["you're tripping at your grandma's funeral.", 'and grandma just sat up to say hi.']),
    'classroom': ([('You take a huge hit', 'before the math test'), ('Focus -100', 'the board is breathing'), ('Pop quiz: NOW', 'reality: optional')],
                  ["you're tripping in the middle of a math test.", 'and your teacher just started floating.']),
    'dinner': ([('You take a huge hit', 'family dinner in 5 min'), ('Social -50', 'pass the potatoes'), ('Family dinner', 'the roast is staring')],
               ["you're tripping at family dinner.", "and everyone's heads just started spinning."]),
}
# what floats past in the trip: words from the place (callbacks), and how the trip goes
TRIP_WORDS = {'home': ['breathe', 'the walls', 'lava', 'is the couch alive', 'ok ok ok'],
              'funeral': ['hi sweetie', 'R.I.P.', 'she looks great', 'grandma??', 'eat something'],
              'classroom': ['x² + 2x − 8 = 0', 'x = ?', 'π', 'show your work', 'pencils down'],
              'dinner': ['pass the salt', 'how is school', 'more roast?', 'elbows off the table', 'say grace']}
# 2026-12-19 Muse 'Story Formats: Plot and Voices': the trip as a 5-beat plot (sober 0-3 s, onset 3-6, escalation 6-11,
# peak 11-17 with a 1 s silence, comedown 17-22) with three voices: INNER (the tripper's own voice, more echo as the trip
# deepens), OUTER (what he says out loud, dry, half a second late) and one person of the place, dry and completely normal.
# (t, who, line). Knob `plot` picks one of the place's.
# 2026-12-22, every plot rewritten (Dylan: "the tripping at grandma's funeral was psychedelic's best post"). The old ones opened on a question about
# existence and answered it with aphorisms; now the first line is a question about the impossible thing that is ALREADY in the picture (she sits
# up while he says it), each line is caused by the one before, somebody normal turns it over in the comedown, and the last line changes what the first
# one meant. What the lines say is what trip.html shows then: 1.1 s the impossible thing (grandma up and waving, the teacher off the floor and
# turning, the heads spinning and the roast in the air, the living room swelling), 7.4 s the room flies apart, 12-17 s the realm, 17 s the room again.
# after: 'still' = the impossible thing is still going on at the end, 'calm' = it is over and nobody saw it. number: x^2 + 2x - 8 = 0 is on
# the blackboard behind him; its answers are 2 and -4, and there are three of them left in the room.
TRIP_PLOTS = {
    'funeral': [
        dict(name='eulogy', npc=('AUNT', 'af_sarah'), after='still', beats=[
            (0.4, 'INNER', 'why is grandma sitting up at her own funeral?'), (3.6, 'AUNT', "you're up, sweetheart."),
            (5.0, 'OUTER', 'yep. so is she.'), (6.8, 'INNER', "nobody else is looking. she's waving. do not wave back."),
            (12.2, 'INNER', 'i waved back.'), (13.9, 'OUTER', "she's... taking it well."),
            (17.4, 'AUNT', "don't mind her, dear. she can't sit still."), (19.6, 'INNER', 'so everybody sees her.')]),
        dict(name='casket', npc=('AUNT', 'af_sarah'), after='calm', beats=[
            (0.4, 'INNER', 'what does grandma want at her own funeral?'), (3.6, 'AUNT', 'go on. say goodbye to her.'),
            (5.0, 'OUTER', 'bye. i mean. goodbye.'), (6.8, 'INNER', "she's whispering. she wants to switch places. just for a minute."),
            (12.2, 'INNER', 'one minute. what could go wrong?'), (13.9, 'OUTER', 'one minute, grandma.'),
            (17.4, 'AUNT', 'you look so much like her.'), (19.6, 'INNER', 'one more minute, sweetheart.')]),
        dict(name='hymn', npc=('AUNT', 'af_sarah'), after='still', beats=[
            (0.4, 'INNER', 'why is grandma singing at her own funeral?'), (3.6, 'AUNT', 'louder, dear. she loved your voice.'),
            (5.0, 'OUTER', "she's louder than me."), (6.8, 'INNER', "she's taking the high part. every high note lifts her."),
            (12.2, 'INNER', 'if we stop singing, she comes down.'), (13.9, 'OUTER', 'one more verse! everybody!'),
            (17.4, 'AUNT', 'that was eleven verses, honey.'), (19.6, 'INNER', "she's still holding the last note.")]),
        dict(name='replay', npc=('AUNT', 'af_sarah'), after='calm', beats=[
            (0.4, 'INNER', 'why does grandma keep sitting up?'), (3.6, 'AUNT', 'you remember uncle ray, sweetheart?'),
            (5.0, 'OUTER', 'you asked me that. four times.'), (6.8, 'INNER', 'same lilies. same cough. it restarts when somebody says the word.'),
            (12.2, 'INNER', 'nobody can say goodbye.'), (13.9, 'OUTER', 'how about... see you later?'),
            (17.4, 'AUNT', 'well. goodbye, honey.'), (19.6, 'INNER', 'oh no. here comes grandma.')]),
        dict(name='gone', npc=('AUNT', 'af_sarah'), after='calm', beats=[
            (0.4, 'INNER', 'why is grandma waving my drawing at me?'), (3.6, 'AUNT', 'she kept every one of them.'),
            (5.0, 'OUTER', 'even the horse?'), (6.8, 'INNER', "it's the horse. she's pointing at it. she wants to know."),
            (12.2, 'INNER', 'it was never a horse.'), (13.9, 'OUTER', "it's you, grandma."),
            (17.4, 'AUNT', 'we never knew what that was.'), (19.6, 'INNER', 'she wanted me to say it.')]),
    ],
    'classroom': [
        dict(name='question14', npc=('TEACHER', 'bm_george'), after='still', beats=[
            (0.4, 'INNER', 'why is the teacher floating during my exam?'), (3.6, 'TEACHER', 'eyes on your own paper.'),
            (5.0, 'OUTER', 'they are. they super are.'), (6.8, 'INNER', 'question fourteen. is the teacher floating? yes, or no.'),
            (12.2, 'INNER', "yes, i'm crazy. no, i'm lying."), (13.9, 'OUTER', 'can i skip one?'),
            (17.4, 'TEACHER', 'nobody skips fourteen.'), (19.8, 'INNER', 'everybody wrote yes.')]),
        dict(name='slides', npc=('TEACHER', 'bm_george'), after='calm', beats=[
            (0.4, 'INNER', 'who wrote the last slide of my presentation?'), (3.6, 'TEACHER', "whenever you're ready."),
            (5.0, 'OUTER', 'born ready. so ready.'), (6.8, 'INNER', "slide one says: he's about to float. slide two says: don't tell him."),
            (12.2, 'INNER', 'whatever it says next, happens.'), (13.9, 'OUTER', 'any... questions?'),
            (17.4, 'TEACHER', "one. what's on the last slide?"), (19.8, 'INNER', "it says he'll ask that.")]),
        dict(name='attendance', npc=('TEACHER', 'bm_george'), after='calm', beats=[
            (0.4, 'INNER', 'who just said here when he called my name?'), (3.6, 'TEACHER', 'settle down. answer when called.'),
            (5.0, 'OUTER', 'here. sorry. also here.'), (6.8, 'INNER', 'from the back row. in my voice. he sounded more sure.'),
            (12.2, 'INNER', "if he's here, where am i?"), (13.9, 'OUTER', 'one of us is late.'),
            (17.4, 'TEACHER', 'sit down. both of you.'), (19.8, 'INNER', 'we sat down.')]),
        dict(name='program', npc=('TEACHER', 'bm_george'), after='still', beats=[
            (0.4, 'INNER', "why does the teacher know what i'm thinking?"), (3.6, 'TEACHER', 'i know what all of you are thinking.'),
            (5.0, 'OUTER', 'no you... okay.'), (6.8, 'INNER', 'think of a wall. he looked at me: nice wall.'),
            (12.2, 'INNER', 'do not think about who i like.'), (13.9, 'OUTER', 'did everybody hear that?'),
            (17.4, 'TEACHER', 'the whole class did. she says maybe.'), (19.8, 'INNER', 'i never asked her.')]),
        dict(name='number', npc=('TEACHER', 'bm_george'), after='calm', beats=[
            (0.4, 'INNER', "why does the teacher float when we're wrong?"), (3.6, 'TEACHER', 'seven of you. find me x.'),
            (5.0, 'OUTER', 'is it... nine?'), (6.8, 'INNER', 'he went up. now the desks. one right answer brings it all back.'),
            (12.2, 'INNER', "two! it's two! x is two!"), (13.9, 'OUTER', 'x equals two!'),
            (17.4, 'TEACHER', 'correct. and the other answer?'), (19.8, 'INNER', 'minus four. we were seven.')]),
    ],
    'dinner': [
        dict(name='gravy', npc=('MOM', 'af_nicole'), after='calm', beats=[
            (0.4, 'INNER', "why are my parents' heads spinning at dinner?"), (3.6, 'MOM', 'so. the job. tell us everything.'),
            (5.4, 'OUTER', "it's going... great."), (6.8, 'INNER', 'they spin faster when i lie. okay. so. say the small true thing.'),
            (12.2, 'MOM', 'you seem different tonight.'), (13.8, 'OUTER', 'i got fired in march.'),
            (17.4, 'DAD', 'we know, kid. eat.'), (19.2, 'INNER', "they've been dizzy since march.")]),
        dict(name='grace', npc=('MOM', 'af_nicole'), after='still', beats=[
            (0.4, 'INNER', 'why did the roast just say my name?'), (3.6, 'MOM', "why don't you say grace tonight."),
            (5.4, 'OUTER', 'love to. huge fan of grace.'), (6.8, 'INNER', "thank you for the food. the food says: don't mention it."),
            (12.2, 'MOM', 'that was very specific.'), (13.8, 'OUTER', 'it had some notes.'),
            (17.4, 'DAD', 'amen. you carve tonight, kid.'), (19.2, 'INNER', 'it knows my name.')]),
        dict(name='seconds', npc=('MOM', 'af_nicole'), after='calm', beats=[
            (0.4, 'INNER', 'why is my plate full every time i blink?'), (3.6, 'MOM', 'more potatoes?'),
            (5.4, 'OUTER', 'i just finished... okay.'), (6.8, 'INNER', 'i eat. i blink. they come back. i have been eating since tuesday.'),
            (12.2, 'MOM', 'you barely touched it.'), (13.8, 'OUTER', 'i touched it nine times.'),
            (17.4, 'DAD', 'when it runs out, you go home.'), (19.2, 'INNER', 'so i blinked.')]),
        dict(name='prediction', npc=('MOM', 'af_nicole'), after='calm', beats=[
            (0.4, 'INNER', 'why does mom answer before i ask?'), (3.6, 'MOM', "no. you can't take the car tonight."),
            (5.4, 'OUTER', 'can i take the... oh.'), (6.8, 'INNER', "she's one question ahead. okay. ask her about saturday."),
            (12.2, 'MOM', 'yes. you marry her.'), (13.8, 'OUTER', 'marry who?'),
            (17.4, 'DAD', 'stay in tonight, kid.'), (19.2, 'INNER', 'what happens in the car?')]),
        dict(name='selfmodel', npc=('MOM', 'af_nicole'), after='calm', beats=[
            (0.4, 'INNER', 'who is that guy in my spot?'), (3.6, 'MOM', 'eat up, honey. both of you.'),
            (5.4, 'OUTER', 'both of who?'), (6.8, 'INNER', "he's eating my potatoes. he has my laugh. he's better at it."),
            (12.2, 'MOM', "you've been so happy lately."), (13.8, 'OUTER', 'thanks. i think.'),
            (17.4, 'DAD', 'proud of you, kid.'), (19.2, 'INNER', "he wasn't looking at me.")]),
    ],
    'home': [
        dict(name='breathing', npc=(None, None), after='calm', beats=[
            (0.4, 'INNER', 'why is my living room breathing?'), (3.8, 'INNER', 'houses settle. houses do not inhale.'),
            (6.8, 'INNER', "i held my breath. it held its breath. now we're both pretending."), (12.2, 'INNER', 'okay. on three, we both breathe.'),
            (17.6, 'INNER', 'one. two... it went on two.')]),
        dict(name='haunted', npc=(None, None), after='calm', beats=[
            (0.4, 'INNER', 'who is that guy on my couch?'), (3.8, 'INNER', "he can't hear me. i've been yelling since monday."),
            (6.8, 'INNER', 'i moved one lamp. okay. i moved everything. he turned up the tv.'), (12.2, 'INNER', "i'm not the one who lives here."),
            (17.6, 'INNER', 'fine. he can stay until spring.')]),
        dict(name='lamp', npc=(None, None), after='calm', beats=[
            (0.4, 'INNER', 'why did my lava lamp just say my name?'), (3.8, 'INNER', 'it said it slowly. like it was reading it.'),
            (6.8, 'INNER', "it's been awake since nineteen seventy one. it only wants one thing."), (12.2, 'INNER', 'nobody ever turns it off.'),
            (17.6, 'INNER', 'i turned it off. it said: finally. so did the fridge.')]),
        dict(name='oven', npc=(None, None), after='calm', beats=[
            (0.4, 'INNER', 'what did i come into this room for?'), (3.8, 'INNER', 'i had it in the hallway. it was important.'),
            (6.8, 'INNER', 'the walls are gone. the planet is gone. okay. retrace your steps.'), (12.2, 'INNER', 'it was before the stars. it was warm.'),
            (17.6, 'INNER', 'the oven. i left the oven on.')]),
        dict(name='second', npc=(None, None), after='calm', beats=[
            (0.4, 'INNER', 'how long have i been standing here?'), (3.8, 'INNER', 'i sat down for a second. then i stood up for a second.'),
            (6.8, 'INNER', 'there goes the couch. there goes the street. long second.'), (12.2, 'INNER', 'everyone i know is very, very old.'),
            (17.6, 'INNER', "the pizza's still hot.")]),
    ],
}
# 2026-12-28 (Dylan: "we need to greatly improve some of this content"): the trip in three beats (tripacts.html, studio/trip_acts.py),
# 17 s instead of 22: frame one is already the wrong thing, close, with the title; a person of the place answers as if nothing were wrong;
# every head turns at once; at the song's drop the thing is huge and it is the one asking; and when he is back somebody normal says the
# last line over the picture frame one had, so it loops. Everything is said before the drop or after the song, never over it.
# title (3 to 6 words, on frame one), ask (him), says (somebody of the place), know (him, all heads turned), big (the thing, at the drop), last.
def _act(title, ask, says, know, big, last): return dict(title=title, ask=ask, says=says, know=know, big=big, last=last)


TRIP_ACTS = {
    # dinner: MOM; the roast asks
    'gravy': _act('tripping at family dinner', 'does anybody else see that?', 'eat, honey.', 'they know.', "so. how's school?", '...so are you having seconds?'),
    'grace': _act('tripping while saying grace', 'thank you for... him.', 'go on, honey.', 'he bowed his head too.', "don't mention it.", 'amen. you carve.'),
    'seconds': _act('my plate keeps refilling', 'i just finished this.', 'more potatoes?', 'i started on tuesday.', 'you barely touched me.', 'you barely touched it.'),
    'prediction': _act('tripping with my parents', 'can i...', 'no.', "i didn't ask yet.", "ask me what's for dessert.", 'pie. before you ask.'),
    'selfmodel': _act("there's another me at dinner", 'who is that?', "don't stare at your brother.", "i don't have a brother.", "he's better at it.", 'you two are so alike.'),
    # classroom: TEACHER; the x asks
    'question14': _act('tripping during a pop quiz', 'x is leaving.', 'eyes on the board.', 'x told everybody.', 'find me.', 'that was question one.'),
    'slides': _act('tripping during my presentation', 'next slide, please.', 'this is a chalkboard.', 'then what is that?', 'any questions?', 'so that was your whole report?'),
    'attendance': _act("i'm late and i'm already here", 'here.', 'you already said here.', 'in my voice.', 'one of us is late.', 'sit down. both of you.'),
    'program': _act('my teacher hears me thinking', 'nice tie. no. stop thinking.', "thank you. it's new.", 'they all heard that.', 'we heard that too.', 'she says maybe, by the way.'),
    'number': _act('tripping at the chalkboard', 'is it... nine?', 'ask it nicely.', 'zero is looking at me.', 'i was two. the whole time.', 'it was two.'),
    # funeral: AUNT; grandma asks
    'eulogy': _act("tripping at grandma's funeral", 'she just winked.', 'she always did.', 'do not wave back.', 'you got so tall!', '...so who wants soup?'),
    'casket': _act('grandma wants to switch places', "she's whispering.", 'what does she want?', 'to switch. for a minute.', "one minute. i'll be quick.", 'you look so much like her.'),
    'hymn': _act('grandma is singing at her funeral', "she's taking the high part.", 'she always did.', 'nobody stop singing.', 'one more verse!', 'that was eleven verses.'),
    'replay': _act('grandma keeps coming back', 'she winked. again.', "that's four times.", 'nobody say goodbye.', 'did somebody say goodbye?', 'well. goodbye, honey.'),
    'gone': _act('grandma kept my drawing', 'she kept the horse.', "we thought it's a dog.", "it's not a horse either.", "it's me, isn't it?", 'so it is a dog.'),
    # home: nobody else is in; the lamp asks
    'breathing': _act('my living room is breathing', 'inhale.', 'exhale.', 'everything just looked at me.', 'this is our favorite part.', 'it has been four minutes.'),
    'haunted': _act("i don't think i live here", 'how long have you been there?', 'since seventy one.', 'the plant knows too.', "you're the one visiting.", 'stay as long as you want.'),
    'lamp': _act('my lamp said my name', 'say it again.', 'you know your name.', 'they all know my name.', 'nobody ever turns me off.', 'goodnight.'),
    'oven': _act('i forgot why i came in here', 'what did i come in for?', 'we hoped you knew.', 'it was important.', 'it was round. warm.', "the pizza's in the oven."),
    'second': _act('i sat down for a second', 'what time is it?', 'yes.', 'there goes the couch.', 'that was one second.', "the pizza's still hot."),
}
TRIP_WHO = {'dinner': ('MOM', 'ROAST', 'roast'), 'classroom': ('TEACHER', 'X', 'x'), 'funeral': ('AUNT', 'GRANDMA', 'grandma'), 'home': ('LAMP', 'LAMP', 'the lamp')}      # who answers, who asks at the drop, its name
TRIP_SING = {'dinner': ['pass', 'the', 'salt', ''], 'classroom': ['pass', 'it', 'on', ''], 'funeral': ['one', 'for', 'grandma', ''], 'home': ['one', 'more', 'slice', '']}      # what everybody mouths on the beat while the thing crosses the universe (written, not voiced: the song is playing)
TRIP_DUO = ['santa', 'elf', 'none', 'none']       # the two hats in at most half of them (2026-12-28)
TRIP_PLOT = {pl: ps[0] for pl, ps in TRIP_PLOTS.items()}          # each place's first
NPC_VOICE = {'AUNT': 'af_sarah', 'TEACHER': 'bm_george', 'MOM': 'af_nicole', 'DAD': 'am_adam'}

# 2026-12-19 Dylan: the trips get longer "with more story during the trip based on where they are, with trippy voices from
# the characters like grandma or the teacher ... delayed, with time modulation". Who speaks in each place (Kokoro voice,
# pitch factor for the warp) and what they say during the trip, after the absurd moment; three are picked a video.
TRIP_TALK = {
    'home': [('am_onyx', .72, "we have always been breathing."), ('am_onyx', .72, 'the couch remembers you.'), ('af_bella', .8, 'you left the stove on in nineteen ninety eight.'),
             ('am_onyx', .7, 'turn it up. we like this part.'), ('af_bella', .82, 'the lava lamp is your mother now.')],
    'funeral': [('af_sarah', .84, "sweetie, you look so tall."), ('af_sarah', .84, "eat something. there's soup."), ('af_sarah', .82, "don't tell your mother i'm up."),
                ('af_sarah', .8, 'is that the music you kids listen to? i love it.'), ('af_sarah', .84, "i'm not dead, i'm just resting my eyes.")],
    'classroom': [('bm_george', .8, 'show. your. work.'), ('bm_george', .78, 'pencils down. forever.'), ('bm_george', .8, 'x equals... you.'),
                  ('bm_george', .78, 'this will be on the test of your life.'), ('bf_emma', .84, 'can i copy your answers? all of them? forever?')],
    'dinner': [('af_nicole', .84, 'so... how is school?'), ('am_adam', .8, 'pass the salt. pass it. pass it.'), ('am_adam', .78, 'the roast says hi.'),
               ('af_nicole', .82, "elbows off the table. off the planet."), ('am_adam', .8, 'we need to talk about your grades. and your aura.')],
}
TRIP_FLAVOR = ['realm', 'tunnel', 'mandala']        # dome + entities; an endless tunnel ride; a mirrored mandala of the place
TRIP_CAM = ['game', 'low', 'close']                  # the classic game view; a low wide angle; tight on his face, pulling out at the absurd moment
DUO = ['santa', 'elf', 'santa', 'elf', 'none']   # studio/duo.py: the network's two characters in most videos (Dylan, 2026-12-18); 'none' keeps the plain Sim now and then


def trip_shots(r):
    """Four shots with hard cuts: setup, onset, the absurd moment from his eyes (or a reaction), his reaction; no shot twice in a row."""
    a = r.choice(['wide', 'low', 'top']); b = r.choice([x for x in ['face', 'face', 'dutch', 'low'] if x != a])
    c = r.choice(['pov', 'pov', 'pov', 'wide']); d = r.choice([x for x in ['face', 'dutch', 'top', 'low', 'wide'] if x not in (b, c)])
    return [a, b, c if c != b else 'pov', d]


MOMENT_NEEDS = {'trip': ['Fun', 'Vibes', 'Reality', 'Energy'], 'memory': ['Fun', 'Comfort', 'Summer', 'Energy']}

# NYC trips: decorative street labels around the route, and a destination with a plausible walk/bike/ride time
NYC_AREAS = {
    'williamsburg': (['Bedford Av', 'McCarren Park', 'N 7th St', 'Domino Park', 'East River'],
                     [('McCarren Park', 9, 0.4), ('Domino Park', 12, 0.6), ('Bedford Av station', 6, 0.3), ('the Williamsburg Bridge', 18, 0.9)]),
    'east-village': (['St Marks Pl', 'Tompkins Sq', 'Avenue A', 'Washington Sq', 'East River'],
                     [('Tompkins Square Park', 8, 0.4), ('Washington Square Park', 16, 0.8), ('Union Square', 14, 0.7), ('Astor Place', 7, 0.35)]),
    'brooklyn': (['7th Av', 'Prospect Park', 'Flatbush Av', 'Grand Army Plaza', 'Gowanus'],
                 [('Prospect Park', 11, 0.5), ('Grand Army Plaza', 9, 0.45), ('Barclays Center', 17, 0.85), ('the Gowanus Canal', 15, 0.7)]),
    'midtown': (['5th Av', 'Bryant Park', '42nd St', 'Central Park', 'Hudson River'],
                [('Bryant Park', 7, 0.35), ('Grand Central', 10, 0.5), ('Central Park', 19, 1.0), ('Times Square', 8, 0.4)]),
}
ACCENT = ['#2f7cf6', '#e0463c', '#0bb07b', '#f2a20c', '#8a4bf2', '#ff5aa8']


def spec(kind, seed, pick=None):
    """pick(name, options, rng) chooses (the renderer passes knobs.pick, so the words are recorded and learnable)."""
    r = random.Random('%s:%d' % (kind, seed))            # a string seed: neighbouring seeds give unrelated picks
    pk = pick or (lambda name, opts, rng: rng.choice(opts))
    if kind == 'home':
        return dict(objective=pk('objective', HOME_OBJECTIVE, r), title=pk('title', HOME_TITLE, r), sub=pk('joke', HOME_SUB, r), shirt=r.choice(HOME_SHIRT), cap=r.choice(HOME_SHIRT))
    if kind == 'trip':
        place = pk('place', sorted(TRIP_PLACES), r); own, say = TRIP_PLACES[place]
        plots = TRIP_PLOTS[place]; plot = plots[[x['name'] for x in plots].index(pk('plot', [x['name'] for x in plots], random.Random('plot:%d' % seed)))]
        bank = own or TRIP_LINES
        line = pk('message', [a + ' / ' + b for a, b in bank], r).split(' / ')
        return dict(mode=kind, place=place, say=say, lines=line, needs=MOMENT_NEEDS[kind], wallpaper=pk('wallpaper', SIMS_PAPER, r), shirt=r.choice(SIMS_SHIRT), gem=False,
                    flavor=pk('flavor', TRIP_FLAVOR, r), cam=pk('angle', TRIP_CAM, r), words=r.sample(TRIP_WORDS[place], 4),
                    people=pk('entities', ['place', 'jesters'], r) if place != 'home' else 'jesters', shots=trip_shots(r), wedges=r.choice([6, 8, 12]), hue0=round(r.random(), 2), duo=pk('duo', TRIP_DUO, r),
                    talk=r.sample(TRIP_TALK[place], 3), plot=plot['beats'], plotname=plot['name'], after=plot.get('after', 'calm'))
    if kind in ('trip', 'memory'):
        bank = TRIP_LINES if kind == 'trip' else MEMORY_LINES
        line = pk('message', [a + ' / ' + b for a, b in bank], r).split(' / ')
        return dict(mode=kind, lines=line, needs=MOMENT_NEEDS[kind], wallpaper=pk('wallpaper', SIMS_PAPER, r), shirt=r.choice(SIMS_SHIRT), gem=False, duo=pk('duo', DUO, r))
    if kind == 'ps2':
        return dict(title=pk('title', PS2_TITLE, r), sub=pk('joke', PS2_SUB, r), prompt=pk('prompt', PS2_PROMPT, r), plate=r.choice(PS2_PLATE),
                    car=r.choice(PS2_CAR), cardigan=r.choice(PS2_CARDIGAN), stars=r.randint(3, 5))
    if kind == 'sims':
        line = pk('message', [a + ' / ' + b for a, b in SIMS_LINES], r).split(' / ')
        return dict(lines=line, needs=r.choice(SIMS_NEEDS), wallpaper=pk('wallpaper', SIMS_PAPER, r), shirt=r.choice(SIMS_SHIRT), gem=False, duo=pk('duo', DUO, r))
    area = pk('area', sorted(NYC_AREAS), r); places, dests = NYC_AREAS[area]
    d, m, mi = dests[[x[0] for x in dests].index(pk('place', [x[0] for x in dests], r))]
    return dict(destination=d, minutes=m, distance=mi, unit='mi', places=places, accent=r.choice(ACCENT), seed=r.randint(1, 999))


if __name__ == '__main__':
    import json, sys
    print(json.dumps(spec(sys.argv[1], int(sys.argv[2])), ensure_ascii=False))
