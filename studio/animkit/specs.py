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
# (t, who, line). The lines are Muse's, per place.
TRIP_PLOT = {
    'funeral': dict(npc=('AUNT', 'af_sarah'), beats=[
        (0.4, 'INNER', 'can the people we lose still see us?'),
        (3.6, 'AUNT', "you're up, sweetheart."), (5.0, 'OUTER', 'yep. ready.'),
        (6.8, 'INNER', 'the words are... swimming. just say her name. say her name normal.'),
        (12.2, 'INNER', 'she knows. she always knew.'), (14.6, 'OUTER', 'she... had a great sense of humor.'),
        (17.4, 'AUNT', "beautiful. she would've loved that."), (19.6, 'INNER', "she can. that's the problem.")]),
    'classroom': dict(npc=('TEACHER', 'bm_george'), beats=[
        (0.4, 'INNER', 'what if one question asks who you really are?'),
        (3.6, 'TEACHER', 'eyes on your own paper.'), (5.0, 'OUTER', 'they are. they super are.'),
        (6.8, 'INNER', "don't answer that one. answer the normal ones."),
        (12.2, 'INNER', 'if i write anything, it counts as a confession.'),
        (17.4, 'TEACHER', 'question fourteen was a trick. nobody got it.'), (19.8, 'INNER', 'i left it blank.')]),
    'dinner': dict(npc=('MOM', 'af_nicole'), beats=[
        (0.4, 'INNER', 'is the me they love even the real one?'),
        (3.6, 'MOM', 'so. the job. tell us everything.'), (5.4, 'OUTER', "it's... going."),
        (6.8, 'INNER', "it's coming to me. everything at this table comes to me eventually."),
        (12.2, 'MOM', 'you seem different tonight.'), (14.4, 'OUTER', 'new... haircut.'),
        (17.4, 'DAD', 'proud of you, kid.'), (19.2, 'INNER', 'he never says that.')]),
    'home': dict(npc=(None, None), beats=[
        (0.4, 'INNER', 'am i ever really alone, or just unwatched?'),
        (3.8, 'INNER', "houses settle. that's a thing houses do."),
        (6.8, 'INNER', 'i live alone. i live alone. say it like a spell.'),
        (12.2, 'INNER', "okay. whoever's hosting, i'm a guest now."),
        (17.6, 'INNER', 'never alone. see? fine.')]),
}
NPC_VOICE = {'AUNT': 'af_sarah', 'TEACHER': 'bm_george', 'MOM': 'af_nicole', 'DAD': 'am_adam'}

# 2026-12-19 Dylan: "The tripping at grandma's funeral was psychedelic's best post. I think these psychedelic stories
# should become our main content format for that." Four plots were four videos; more plots per place, written to the same
# five beats (sober 0-3 s, onset, escalation, the peak line at 12.2 after a silence, the comedown from 17.4 with a last
# line that re-reads the first). TRIP_PLOT's own plot is each place's first; knob `plot` picks one.
# 2026-12-21 Dylan: "trippier subject matters about existence ... big heavy questions off the bat that draw the user in to
# stay": every plot's first line (0.4 s) is now a heavy question (can the people we lose still see us? is my mind just a
# program?), the trip goes into it and the last line lands on it again, sharper; two new plots per place on the hard
# questions (recurrence, mind after death, computable mind, reality as numbers, prediction, the self as a model, a world
# made a second ago, something rather than nothing).
MORE_PLOTS = {
    'funeral': [
        dict(name='casket', npc=('AUNT', 'af_sarah'), beats=[
            (0.4, 'INNER', 'is gone a place, or just a word?'),
            (3.6, 'AUNT', 'go on. say goodbye to her.'), (5.0, 'OUTER', 'bye. i mean. goodbye.'),
            (6.8, 'INNER', "she winked. she did not wink. she is winking with her whole face."),
            (12.2, 'INNER', "she's not gone. she's just ahead of us."), (14.6, 'OUTER', 'save me a seat.'),
            (17.4, 'AUNT', 'that was lovely, honey.'), (19.6, 'INNER', 'gone is a word. she winked.')]),
        dict(name='hymn', npc=('AUNT', 'af_sarah'), beats=[
            (0.4, 'INNER', 'what if we are all the same song?'),
            (3.6, 'AUNT', 'louder, dear. she loved your voice.'), (5.0, 'OUTER', 'so loud. yep.'),
            (6.8, 'INNER', "the organ is breathing. the notes have colors. don't sing the colors."),
            (12.2, 'INNER', "we're all one song in different coats."), (14.6, 'OUTER', 'amen. again.'),
            (17.4, 'AUNT', 'you sang her part.'), (19.6, 'INNER', 'i never learned her part.')]),
        dict(name='replay', npc=('AUNT', 'af_sarah'), beats=[
            (0.4, 'INNER', "what if i've lived this exact day before?"),
            (3.6, 'AUNT', 'you remember uncle ray, sweetheart?'), (5.0, 'OUTER', 'every time. i mean. yes.'),
            (6.8, 'INNER', 'same lilies. same cough in the back. i know the next word.'),
            (12.2, 'INNER', "if it comes around again, i'll hug her longer."), (14.6, 'OUTER', 'can i get one more hug?'),
            (17.4, 'AUNT', 'of course, honey. come here.'), (19.6, 'INNER', "i've said that before. exactly that.")]),
        dict(name='gone', npc=('AUNT', 'af_sarah'), beats=[
            (0.4, 'INNER', 'where does a mind go when the brain stops?'),
            (3.6, 'AUNT', 'she kept every one of your drawings.'), (5.0, 'OUTER', 'all of them? even the horse?'),
            (6.8, 'INNER', 'the room is full of her. or full of my copy of her.'),
            (12.2, 'INNER', 'was she a person, or a pattern?'), (14.6, 'OUTER', "she's in the drawings."),
            (17.4, 'AUNT', 'keep drawing, honey.'), (19.6, 'INNER', 'patterns copy. where did she go?')]),
    ],
    'classroom': [
        dict(name='slides', npc=('TEACHER', 'bm_george'), beats=[
            (0.4, 'INNER', 'is anyone actually conscious, or just acting it?'),
            (3.6, 'TEACHER', "whenever you're ready."), (5.0, 'OUTER', 'born ready. so ready.'),
            (6.8, 'INNER', 'slide two is looking back at me. do not make eye contact with slide two.'),
            (12.2, 'INNER', 'there is no report. there is only the volcano.'), (14.6, 'OUTER', 'any... questions?'),
            (17.4, 'TEACHER', 'best one this year. a plus.'), (19.8, 'INNER', 'i never changed the slide.')]),
        dict(name='attendance', npc=('TEACHER', 'bm_george'), beats=[
            (0.4, 'INNER', 'what does it even mean to be here?'),
            (3.6, 'TEACHER', 'attendance. answer when called.'), (5.0, 'OUTER', 'here. not yet. sorry.'),
            (6.8, 'INNER', "what if he calls my name and i don't recognize it."),
            (12.2, 'INNER', 'here. what a thing to say. as if anyone knows.'),
            (17.4, 'TEACHER', "that's everyone. all present."), (19.8, 'INNER', 'he never called my name.')]),
        dict(name='program', npc=('TEACHER', 'bm_george'), beats=[
            (0.4, 'INNER', 'is my mind just a program?'),
            (3.6, 'TEACHER', 'today: algorithms. step by step.'), (5.0, 'OUTER', 'step. by. step.'),
            (6.8, 'INNER', 'every thought is one more line of code. somebody wrote line one.'),
            (12.2, 'INNER', "if i'm a program, who pressed run?"), (14.6, 'OUTER', 'can i see the source code?'),
            (17.4, 'TEACHER', "that's next semester."), (19.8, 'INNER', "it's still running.")]),
        dict(name='number', npc=('TEACHER', 'bm_george'), beats=[
            (0.4, 'INNER', 'what if this world is just numbers, projected?'),
            (3.6, 'TEACHER', 'today: coordinates. every point is a number.'), (5.0, 'OUTER', 'every point. got it.'),
            (6.8, 'INNER', 'the desk is a number. the window is a number. so is my hand.'),
            (12.2, 'INNER', 'we are the shadow of a bigger math.'), (14.6, 'OUTER', 'what casts the shadow?'),
            (17.4, 'TEACHER', 'good question. not on the test.'), (19.8, 'INNER', 'it is the test.')]),
    ],
    'dinner': [
        dict(name='grace', npc=('MOM', 'af_nicole'), beats=[
            (0.4, 'INNER', 'who are we actually thanking when we say grace?'),
            (3.6, 'MOM', "why don't you say grace tonight."), (5.4, 'OUTER', 'love to. huge fan of grace.'),
            (6.8, 'INNER', 'thank you for the food. the food can hear this. thank the food directly.'),
            (12.2, 'MOM', 'that was... very specific.'), (14.4, 'OUTER', 'the potatoes earned it.'),
            (17.4, 'DAD', "amen. best one we've had."), (19.2, 'INNER', 'the potatoes said amen first.')]),
        dict(name='seconds', npc=('MOM', 'af_nicole'), beats=[
            (0.4, 'INNER', 'does infinity really exist, or only in math?'),
            (3.6, 'MOM', 'more potatoes?'), (5.4, 'OUTER', "yes. no. what's the normal amount."),
            (6.8, 'INNER', 'she keeps scooping. the spoon has no bottom. the bowl goes all the way down.'),
            (12.2, 'MOM', "you've barely touched it."), (14.4, 'OUTER', "i've touched all of it."),
            (17.4, 'DAD', 'leave him be. he cleaned his plate.'), (19.2, 'INNER', 'the bowl was infinite.')]),
        dict(name='prediction', npc=('MOM', 'af_nicole'), beats=[
            (0.4, 'INNER', "what if i'm just my brain's best guess?"),
            (3.6, 'MOM', 'so what are you thinking about?'), (5.4, 'OUTER', 'guessing. mostly.'),
            (6.8, 'INNER', 'my brain guesses the table before i see it. the guesses are winning.'),
            (12.2, 'INNER', "if i'm the guess, who is guessing?"), (14.4, 'OUTER', 'pass the... yes.'),
            (17.4, 'DAD', 'he gets that from you.'), (19.2, 'INNER', 'nobody gets it. it just runs.')]),
        dict(name='selfmodel', npc=('MOM', 'af_nicole'), beats=[
            (0.4, 'INNER', "what if there's no me, just a model?"),
            (3.6, 'MOM', 'penny for your thoughts?'), (5.4, 'OUTER', "they're... not mine."),
            (6.8, 'INNER', 'she heard that. the model heard that. the gravy heard that.'),
            (12.2, 'INNER', 'the model thinks it has thoughts. cute.'), (14.4, 'OUTER', 'great gravy, mom.'),
            (17.4, 'DAD', "leave him be. he's thinking."), (19.2, 'INNER', "something is. not sure it's me.")]),
    ],
    'home': [
        dict(name='doorbell', npc=(None, None), beats=[
            (0.4, 'INNER', 'what if everyone i meet is me, in costume?'),
            (3.8, 'INNER', 'that was the doorbell. or the microwave. or me.'),
            (6.8, 'INNER', 'he can see the whole apartment from there. stand like a person who owns a couch.'),
            (12.2, 'INNER', 'we are both just delivering something.'),
            (17.6, 'INNER', 'tipped myself forty dollars. worth it.')]),
        dict(name='mirror', npc=(None, None), beats=[
            (0.4, 'INNER', 'which one of us is the reflection?'),
            (3.8, 'INNER', "don't look in the mirror. everyone says don't look in the mirror."),
            (6.8, 'INNER', 'i looked. he looked first.'),
            (12.2, 'INNER', "it's just a guy. be nice to him."),
            (17.6, 'INNER', 'goodnight. whichever of us.')]),
        dict(name='something', npc=(None, None), beats=[
            (0.4, 'INNER', 'why is there something instead of nothing?'),
            (3.8, 'INNER', 'the lamp is something. the rug is something. i am something, apparently.'),
            (6.8, 'INNER', 'stare at the empty corner long enough and it starts to hum.'),
            (12.2, 'INNER', 'even nothing has to be somewhere.'),
            (17.6, 'INNER', 'okay. something. but why?')]),
        dict(name='second', npc=(None, None), beats=[
            (0.4, 'INNER', 'what if i appeared one second ago?'),
            (3.8, 'INNER', 'memories and all. the couch. the rent. this exact thought.'),
            (6.8, 'INNER', "i can't prove yesterday happened. nobody can."),
            (12.2, 'INNER', 'every second could be the first one.'),
            (17.6, 'INNER', 'okay. this one. also brand new.')]),
    ],
}
FIRST_PLOT = {'funeral': 'eulogy', 'classroom': 'question14', 'dinner': 'gravy', 'home': 'breathing'}
TRIP_PLOTS = {pl: [dict(TRIP_PLOT[pl], name=FIRST_PLOT[pl])] + MORE_PLOTS[pl] for pl in TRIP_PLOT}
# 2026-12-19 Dylan: the trips get longer "with more story during the trip based on where they are, with trippy voices from
# the characters like grandma or the teacher ... delayed, with time modulation". Who speaks in each place (Kokoro voice,
# pitch factor for the warp) and what they say during the trip, after the absurd moment; three are picked a video.
TRIP_TALK = {
    'home': [('am_onyx', .72, "we have always been breathing."), ('am_onyx', .72, 'the couch remembers you.'), ('af_bella', .8, 'you left the stove on in nineteen ninety eight.'),
             ('am_onyx', .7, 'turn it up. we like this part.'), ('af_bella', .82, 'the lava lamp is your mother now.')],
    'funeral': [('af_sarah', .84, "sweetie, you look so tall."), ('af_sarah', .84, "eat something. you're skin and bones."), ('af_sarah', .82, "don't tell your mother i'm up."),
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
                    people=pk('entities', ['place', 'jesters'], r) if place != 'home' else 'jesters', shots=trip_shots(r), wedges=r.choice([6, 8, 12]), hue0=round(r.random(), 2), duo=pk('duo', DUO, r),
                    talk=r.sample(TRIP_TALK[place], 3), plot=plot['beats'], plotname=plot['name'])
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
