"""Scripts for style `mind` (@psychedelic.station): science explainers of what the brain does in an altered or unusual
state, told as a day (or night) with a clock, in the life-sim look (studio/mind_video.py, studio/animkit/skills/sims/mind.html).

Every topic is a list of beats. A beat is one hard cut with ONE two-line caption (line 1 white, line 2 the topic's colour),
an optional clock (kept until the next beat that sets one) and, for every factual claim, a source chip naming a real
paper or authority (`src`). Lines that are story, not fact ("8 PM. Making a beat."), carry no chip.

    b(clock, scene, line1, line2, src=None, **scene_params)

Scenes (drawn by mind.html):
    room      the duo in a sims set: place couch|bedroom|desk|kitchen|street|ward, act (sit, stand, lie, wake, walk, talk,
              read, laptop, phone, panic, comfort, wave, fly, jerk, flinch, think), who red|blue|both, cam wide|close|face,
              fx [colour, letters, notes, zzz, figure, shapes, tetris, trail, breathe, dim, blur, pulse, glow, voice, fade]
    brain     a glowing point-cloud brain; region (visual, prefrontal, dlpfc, mpfc, temporal, fusiform, amygdala, striatum,
              broca, touch, brainstem, rhinal, dmn, all), net True|'break', label
    receptor  a receptor in a membrane: kind gpcr|channel, mol, lid, block, open, label
    molecule  a ball-and-stick molecule of the real structure: mol (serotonin, psilocin, psilocybin, dmt, dopamine, caffeine,
              propofol, melatonin; 'a>b' morphs a into b, 'a|b' puts two side by side), label
    meters    labelled bars that move: bars [[label, from, to], ...]
    stat      one big figure or word: big, sub
    eeg       scrolling brain-wave traces: wave (awake, alpha, theta, delta, gamma, rem, local, return), label
    notes     a phone notes card being typed: text [lines]
    popout    the synesthesia test: mode plain|colour
    magnets   coloured fridge-magnet letters
    layout    two room plans with the same layout (deja vu)
    pattern   what you see vs how V1 is laid out (Bressloff 2001)
    end       "next in the series"
    enzyme    (kind mystery) a soft wobbling blob with a pocket: mol docks; cut=True snips its leaving part off, make='x'
              turns out molecule x, else it lights up; label
    twist     a PLOT TWIST card: big, sub
    stamp     a NOT PROVEN stamp where the science is unsettled: big, sub
    molecule  also snap=True (atoms fly in and click together), chain=N, tint='#rrggbb' (linked copies changing colour)

kind: 'mind' (no drug), 'mystery' ("why does X happen": question, steps, solve=k / hyp=k; see below) or 'drug' (psychedelic science, education only: no doses or amounts, no way to get or prepare
anything, no "try it"; the real risks are in every one). tests/test_mind.py holds the word rules.
"""


def b(clock, scene, l1, l2, src=None, **kw):
    return dict(kw, clock=clock, scene=scene, cap=[l1, l2], src=src)


TOPICS = {}

# ------------------------------------------------------------------------------------------------ no drug
TOPICS['synesthesia'] = dict(kind='mind', title='What synesthesia feels like', accent='#ff6fb5', next='dejavu', beats=[
    b('7:00 AM', 'room', 'What synesthesia', 'feels like', place='bedroom', act='wake', who='red', fx=['colour'], title=True),
    b(None, 'room', '7 AM. The alarm', 'sounds orange', place='bedroom', act='wake', who='red', fx=['colour'], cam='close'),
    b(None, 'stat', 'About 4 in 100 people', 'blend two senses', src='PREVALENCE · SIMNER 2006', big='~4%', sub='of people have a synesthesia'),
    b('8:10 AM', 'room', '8 AM. Every letter', 'has its own colour', place='desk', act='read', who='red', fx=['letters']),
    b(None, 'notes', 'Tested a year later:', 'the same colours', src='CONSISTENCY · BARON-COHEN 1993', text=['A = red', 'B = blue', 'K = green', '...one year later...', 'A = red  ✓']),
    b(None, 'brain', 'The letter area sits', 'right next to colour', src='RAMACHANDRAN & HUBBARD 2001', region='fusiform', label='LETTERS + COLOUR (V4)'),
    b(None, 'brain', 'In synesthetes', 'the two cross-talk', src='CROSS-ACTIVATION · RAMACHANDRAN & HUBBARD 2001', region='fusiform', net=True, label='CROSS-TALK'),
    b(None, 'meters', 'Their brains have', 'extra wiring there', src='DTI SCANS · ROUW & SCHOLTE 2007', bars=[['WIRING · SYNESTHETES', .3, .86], ['WIRING · EVERYONE ELSE', .3, .45]]),
    b('9:30 AM', 'room', '9:30. A friend', 'brings a test', place='couch', act='talk', who='both'),
    b(None, 'popout', 'Find the 2s hidden', 'among the 5s', mode='plain'),
    b(None, 'popout', 'Synesthetes can see', 'the shape pop out', src='RAMACHANDRAN & HUBBARD 2001', mode='colour'),
    b('12:30 PM', 'room', '12:30. For some,', 'words have tastes', src='LEXICAL-GUSTATORY · WARD & SIMNER 2003', place='kitchen', act='sit', who='red', fx=['colour']),
    b(None, 'room', 'A name can arrive', 'with a flavour', src='WARD & SIMNER 2003', place='kitchen', act='talk', who='both', cam='close'),
    b('3:00 PM', 'room', '3 PM. Your friend', 'bumps their arm', place='street', act='walk', who='both'),
    b(None, 'room', 'Some people feel it', 'on their own arm', src='MIRROR-TOUCH · BLAKEMORE 2005', place='street', act='flinch', who='red', fx=['pulse'], cam='close'),
    b(None, 'brain', 'The touch area fires', 'just from watching', src='BLAKEMORE 2005 · BRAIN', region='touch', label='TOUCH (SOMATOSENSORY)'),
    b(None, 'stat', 'So where do the', 'colours come from?', big='?'),
    b(None, 'magnets', 'Some match a', 'childhood magnet set', src='WITTHOFT & WINAWER 2013'),
    b('5:00 PM', 'room', 'It runs in families,', 'so genes matter too', src='GENOME SCAN · ASHER 2009', place='couch', act='sit', who='both'),
    b('7:00 PM', 'room', '7 PM. Music you', 'can see', place='couch', act='sit', who='red', fx=['notes', 'colour']),
    b(None, 'brain', 'Colour areas fire', 'for spoken words', src='FMRI · NUNN 2002', region='visual', label='COLOUR AREAS V4/V8'),
    b(None, 'stat', 'Not an illness.', 'A different wiring', src='NOT A DSM-5 DIAGNOSIS · APA 2013', big='NOT A DISORDER'),
    b('11:00 PM', 'room', '11 PM. The quiet', 'is dark blue', place='bedroom', act='lie', who='red', fx=['colour', 'dim']),
    b(None, 'end', 'Next in the series:', 'what déjà vu is'),
])

TOPICS['sleepdep'] = dict(kind='mind', title='What 3 days without sleep does to you', accent='#6fe3ff', next='lucid', beats=[
    b('DAY 1 · 7:00 AM', 'room', 'What 3 days without', 'sleep does to you', place='bedroom', act='wake', who='red', title=True),
    b('DAY 1 · 9:00 AM', 'room', 'Day 1. Coffee.', 'Feeling fine', place='kitchen', act='sit', who='red'),
    b('DAY 1 · 4:00 PM', 'receptor', 'All day, adenosine', 'piles up in the brain', src='PORKKA-HEISKANEN 1997 · SCIENCE', kind='gpcr', mol='adenosine', label='ADENOSINE RECEPTOR'),
    b(None, 'molecule', 'Caffeine works by', 'blocking its receptor', src='FREDHOLM 1999 · PHARMACOL REV', mol='caffeine', label='CAFFEINE'),
    b('DAY 1 · 11:00 PM', 'room', '11 PM. You skip', 'bed tonight', place='desk', act='laptop', who='red', fx=['glow']),
    b('DAY 2 · 3:00 AM', 'room', '3 AM. Words slide', 'off the screen', place='desk', act='laptop', who='red', fx=['blur', 'dim']),
    b(None, 'stat', '24 hours awake:', 'like driving drunk', src='DAWSON & REID 1997 · NATURE', big='24 H', sub='performance like being over the limit'),
    b(None, 'brain', 'Before a lapse, memory', 'neurons slow down', src='NIR 2017 · NATURE MEDICINE', region='temporal', label='MEDIAL TEMPORAL LOBE'),
    b(None, 'eeg', 'Bits of the brain', 'nod off by themselves', src='LOCAL SLEEP · VYAZOVSKIY 2011 (RATS)', wave='local', label='LOCAL SLEEP'),
    b('DAY 2 · 7:00 AM', 'room', '7 AM. Weirdly, you', 'feel more awake', place='kitchen', act='stand', who='red'),
    b(None, 'meters', 'Your body clock', 'pushes back at dawn', src='TWO-PROCESS MODEL · BORBÉLY 1982', bars=[['SLEEP PRESSURE', .7, .95], ['BODY-CLOCK ALERTNESS', .2, .75]]),
    b('DAY 2 · 1:00 PM', 'room', '1 PM. One small', 'comment wrecks you', place='couch', act='talk', who='both', face='panic'),
    b(None, 'brain', 'The amygdala reacts', 'about 60% more', src='YOO 2007 · CURRENT BIOLOGY', region='amygdala', label='AMYGDALA'),
    b(None, 'brain', 'Its link to the', 'brakes up front weakens', src='YOO 2007 · CURRENT BIOLOGY', region='prefrontal', net='break', label='PREFRONTAL CORTEX'),
    b('DAY 2 · 4:00 PM', 'room', '4 PM. You read the', 'same line 5 times', place='desk', act='read', who='red', fx=['blur']),
    b(None, 'meters', 'New memories', 'struggle to stick', src='YOO 2007 · NATURE NEUROSCIENCE', bars=[['MEMORY ENCODING', .86, .52]]),
    b('DAY 3 · 2:00 AM', 'room', 'Day 3. The corner', 'of the room moves', place='bedroom', act='sit', who='red', fx=['figure', 'breathe', 'dim']),
    b(None, 'stat', 'By day 3, many', 'people hallucinate', src='REVIEW · WATERS 2018', big='72 H'),
    b(None, 'stat', 'The record: 11 days', 'awake, in 1964', src='RANDY GARDNER · OBSERVED BY DEMENT', big='264 H'),
    b(None, 'brain', 'Sleep also rinses', 'waste out of the brain', src='XIE 2013 · SCIENCE (MICE)', region='all', flow=True, label='GLYMPHATIC FLOW'),
    b('DAY 3 · 9:00 PM', 'room', '9 PM. Finally:', 'sleep', place='bedroom', act='lie', who='red', fx=['zzz']),
    b(None, 'eeg', 'Your brain catches up', 'with extra deep sleep', src='TWO-PROCESS MODEL · BORBÉLY 1982', wave='delta', label='DEEP SLEEP REBOUND'),
    b('DAY 4 · 9:00 AM', 'room', "You don't repay it", 'hour for hour', src='BORBÉLY 1982', place='bedroom', act='wake', who='red'),
    b(None, 'room', 'All-nighters cost a lot.', 'Sleep is the repair', place='kitchen', act='sit', who='both'),
    b(None, 'end', 'Next in the series:', 'what a lucid dream is'),
])

TOPICS['lucid'] = dict(kind='mind', title='What a lucid dream feels like', accent='#b48cff', next='paralysis', beats=[
    b('11:30 PM', 'room', 'What a lucid dream', 'feels like', place='bedroom', act='lie', who='blue', fx=['zzz'], title=True),
    b('1:10 AM', 'eeg', '1 AM. REM sleep:', 'dreams get vivid', src='ASERINSKY & KLEITMAN 1953', wave='rem', label='REM SLEEP'),
    b(None, 'room', 'Your muscles are', 'switched off', src='REM ATONIA · JOUVET 1959', place='bedroom', act='lie', who='blue', cam='close'),
    b('3:40 AM', 'room', '3:40 AM. A street.', 'Something feels off', place='street', act='walk', who='blue', fx=['breathe', 'shapes']),
    b(None, 'room', 'Text keeps changing', 'every time you look', src='LABERGE & RHEINGOLD 1990', place='street', act='phone', who='blue', fx=['shapes']),
    b(None, 'room', 'And you realise:', '"I\'m dreaming"', place='street', act='stand', who='blue', fx=['glow'], cam='close'),
    b(None, 'stat', 'Over half of people', 'have had one', src='META-ANALYSIS · SAUNDERS 2016', big='55%', sub='at least one lucid dream'),
    b(None, 'brain', 'The front of the brain', 'switches back on', src='FMRI · DRESLER 2012', region='prefrontal', label='PREFRONTAL CORTEX'),
    b(None, 'eeg', 'Fast 40 Hz waves', 'show up in front', src='EEG · VOSS 2009', wave='gamma', label='~40 HZ (GAMMA)'),
    b(None, 'meters', 'Half asleep,', 'half awake', src='"A HYBRID STATE" · VOSS 2009', bars=[['REM SLEEP', .9, .9], ['SELF-AWARENESS', .15, .8]]),
    b(None, 'room', 'You try to fly.', 'It works', place='street', act='fly', who='blue', fx=['glow', 'shapes']),
    b('3:41 AM', 'stat', 'In 1981, dreamers', 'signalled with their eyes', src='LABERGE 1981', big='← → ← →', sub='eye signals from inside a dream'),
    b(None, 'room', 'Your eyes still move', 'in REM sleep', src='LABERGE 1981', place='bedroom', act='lie', who='blue', cam='face'),
    b(None, 'notes', 'In 2021, dreamers', 'answered maths questions', src='KONKOLY 2021 · CURRENT BIOLOGY', text=['Q: 8 − 6 = ?', 'A: two eye signals', '= 2, from inside REM']),
    b(None, 'room', 'Moving in a dream', 'takes longer', src='ERLACHER 2014', place='street', act='walk', who='blue', fx=['shapes']),
    b(None, 'brain', 'A 40 Hz current made', 'some dreamers lucid', src='VOSS 2014 · NATURE NEUROSCIENCE', region='prefrontal', zap=True, label='40 HZ STIMULATION'),
    b('4:05 AM', 'room', '4:05 AM.', 'You wake up', place='bedroom', act='wake', who='blue'),
    b(None, 'notes', 'You write it down', 'before it fades', text=['3:40, the street', "text wouldn't stay still", 'I knew. I flew.']),
    b('8:00 AM', 'room', 'People train with', 'reality checks by day', src='REVIEW · STUMBRYS 2012', place='kitchen', act='phone', who='blue'),
    b(None, 'room', 'Look at text, look away,', 'look back', src='LABERGE & RHEINGOLD 1990', place='kitchen', act='read', who='blue', cam='close'),
    b(None, 'stat', 'Still real REM sleep,', 'with you awake inside it', src='DRESLER 2012 · SLEEP', big='REM'),
    b(None, 'end', 'Next in the series:', 'what sleep paralysis is'),
])

TOPICS['paralysis'] = dict(kind='mind', title='What sleep paralysis feels like', accent='#ff8a5c', next='dejavu', beats=[
    b('3:12 AM', 'room', 'What sleep paralysis', 'feels like', place='bedroom', act='lie', who='red', fx=['dim'], title=True),
    b('11:40 PM', 'room', '11:40 PM. Drifting off,', 'pictures flicker in', place='bedroom', act='lie', who='red', fx=['shapes']),
    b(None, 'stat', 'Over a third of people', 'see things falling asleep', src='OHAYON 1996 · SLEEP', big='37%', sub='hypnagogic hallucinations'),
    b(None, 'room', 'Played a game all day?', 'It replays', src='STICKGOLD 2000 · SCIENCE', place='bedroom', act='lie', who='red', fx=['tetris']),
    b(None, 'stat', 'Even people with amnesia', 'saw the falling blocks', src='STICKGOLD 2000 · SCIENCE', big='TETRIS', sub="they didn't remember playing"),
    b(None, 'room', 'Then a jolt.', 'You "fall"', src='HYPNIC JERK · ICSD-3', place='bedroom', act='jerk', who='red'),
    b('3:12 AM', 'room', "3:12 AM. You wake", "and can't move", place='bedroom', act='lie', who='red', cam='face', face='panic'),
    b(None, 'eeg', 'Your mind woke up.', "Your body didn't", src='SHARPLESS & BARBER 2011', wave='rem', label='REM PARALYSIS, STILL ON'),
    b(None, 'brain', 'The brainstem keeps', 'the muscles locked', src='REM ATONIA · JOUVET 1959', region='brainstem', label='PONS'),
    b(None, 'room', 'Someone is', 'in the room', place='bedroom', act='lie', who='red', fx=['figure', 'dim']),
    b(None, 'stat', '"The intruder" is one', 'of three classic types', src='CHEYNE 1999', big='3 TYPES', sub='intruder · chest pressure · floating'),
    b(None, 'room', 'A weight on', 'your chest', src='CHEYNE 1999', place='bedroom', act='lie', who='red', fx=['dim', 'pulse'], cam='close'),
    b(None, 'brain', 'A theory: threat alarms', 'fire while you\'re frozen', src='HYPOTHESIS · CHEYNE 1999', region='amygdala', label='AMYGDALA'),
    b(None, 'stat', 'Cultures everywhere', 'have a name for it', src='HUFFORD 1982', big='"OLD HAG"', sub='Newfoundland folklore'),
    b(None, 'stat', 'About 8 in 100 people', 'have it at least once', src='REVIEW · SHARPLESS & BARBER 2011', big='7.6%'),
    b(None, 'stat', 'In students it is', 'closer to 1 in 3', src='SHARPLESS & BARBER 2011', big='28%'),
    b(None, 'meters', 'More likely after', 'short, messy sleep', src='REVIEW · DENIS 2018', bars=[['IRREGULAR SLEEP', .2, .85], ['CHANCE OF AN EPISODE', .2, .72]]),
    b(None, 'room', 'It ends by itself,', 'in seconds to minutes', src='SHARPLESS & BARBER 2011', place='bedroom', act='lie', who='red', fx=['dim']),
    b('3:14 AM', 'room', '3:14. A finger moves.', "It's over", place='bedroom', act='wake', who='red'),
    b('10:00 AM', 'room', 'Your friend says', 'it happens to them too', place='couch', act='talk', who='both'),
    b(None, 'stat', 'Scary, but not', 'dangerous', src='ICSD-3 · AASM', big='HARMLESS'),
    b(None, 'stat', 'Very often? Worth', 'asking a doctor', src='ICSD-3 · AASM', big='ASK'),
    b(None, 'end', 'Next in the series:', 'what déjà vu is'),
])

TOPICS['dejavu'] = dict(kind='mind', title='What déjà vu actually is', accent='#ffd84a', next='flow', beats=[
    b('4:15 PM', 'room', 'What déjà vu', 'actually is', place='street', act='walk', who='both', title=True),
    b(None, 'room', '4:15 PM. A new street.', 'It feels replayed', place='street', act='stand', who='red', fx=['trail'], cam='close'),
    b('4:16 PM', 'room', 'Your friend:', '"you okay?"', place='street', act='talk', who='both'),
    b(None, 'stat', 'About 2 in 3 people', 'have felt it', src='REVIEW · BROWN 2003', big='~2/3'),
    b(None, 'meters', "It's most common", "when you're young", src='BROWN 2003', bars=[['AGE 15-25', .2, .85], ['AGE 60+', .2, .35]]),
    b(None, 'brain', 'Memory has two', 'separate systems', src='BROWN & AGGLETON 2001', region='temporal', label='MEDIAL TEMPORAL LOBE'),
    b(None, 'meters', '"I know this" vs', '"I remember this"', src='BROWN & AGGLETON 2001', bars=[['FAMILIARITY', .2, .95], ['RECOLLECTION', .2, .08]]),
    b(None, 'room', 'Déjà vu: knowing', 'with no memory behind it', src='BROWN 2003', place='street', act='think', who='red', fx=['trail']),
    b(None, 'brain', 'Surgeons can trigger it', 'with a tiny current', src='BARTOLOMEI 2004 · NEUROLOGY', region='rhinal', zap=True, label='RHINAL CORTEX'),
    b(None, 'stat', "In some epilepsy it's", 'the warning sign', src='BANCAUD 1994 · BRAIN', big='AURA'),
    b('4:20 PM', 'room', 'So why did this', 'street feel known?', place='street', act='stand', who='both'),
    b(None, 'notes', 'In 2012 people toured', 'scenes in VR', src='CLEARY 2012', text=['scene 1: new objects', 'scene 2: other objects', '...in the same layout']),
    b(None, 'layout', 'New scenes copied the', 'layout of old ones', src='CLEARY 2012'),
    b(None, 'meters', 'Same layout:', 'more déjà vu', src='CLEARY 2012', bars=[['SAME LAYOUT', .2, .8], ['NEW LAYOUT', .2, .35]]),
    b('4:40 PM', 'room', "You've likely seen", 'a street built like this', place='street', act='walk', who='red'),
    b(None, 'stat', 'The twist: it feels', 'like knowing the future', src='CLEARY & CLAXTON 2018', big='?'),
    b(None, 'meters', "But people couldn't", 'actually predict', src='CLEARY & CLAXTON 2018', bars=[['FEELS LIKE I KNOW', .2, .9], ['ACTUALLY RIGHT', .2, .3]]),
    b(None, 'room', 'Not a glitch in time.', 'A memory side-effect', place='street', act='stand', who='both'),
    b('11:00 PM', 'room', "More often when you're", 'tired or stressed', src='BROWN 2003', place='bedroom', act='sit', who='red'),
    b(None, 'stat', 'Harmless and common.', 'Constant? See a doctor', src='EPILEPSY FOUNDATION', big='OK'),
    b(None, 'room', 'Just a brain', 'double-checking', place='bedroom', act='lie', who='red'),
    b(None, 'end', 'Next in the series:', 'what flow does to you'),
])

TOPICS['flow'] = dict(kind='mind', title='What a flow state does to your brain', accent='#5cf2a0', next='anesthesia', beats=[
    b('8:00 PM', 'room', 'What a flow state', 'does to your brain', place='desk', act='laptop', who='red', fx=['notes'], title=True),
    b(None, 'room', '8 PM. Making a beat.', 'One more loop', place='desk', act='laptop', who='red', fx=['notes']),
    b(None, 'meters', 'Flow shows up when', 'skill meets challenge', src='CSIKSZENTMIHALYI 1990', bars=[['CHALLENGE', .3, .75], ['SKILL', .3, .75]]),
    b(None, 'meters', 'Too hard: anxious.', 'Too easy: bored', src='CSIKSZENTMIHALYI 1990', bars=[['CHALLENGE', .75, .95], ['SKILL', .75, .3]]),
    b('9:30 PM', 'room', '9:30. The room', 'goes quiet', place='desk', act='laptop', who='red', fx=['dim', 'glow']),
    b('10:15 PM', 'room', 'Your inner critic', 'stops talking', src='CSIKSZENTMIHALYI 1990', place='desk', act='laptop', who='red', cam='close'),
    b(None, 'brain', 'Jazz players improvising:', 'a self-monitor area dims', src='FMRI · LIMB & BRAUN 2008', region='dlpfc', label='DORSOLATERAL PREFRONTAL ↓'),
    b(None, 'brain', 'A self-expression area', 'lights up', src='LIMB & BRAUN 2008 · PLOS ONE', region='mpfc', label='MEDIAL PREFRONTAL ↑'),
    b(None, 'stat', 'Freestyle rappers', 'showed the same shift', src='LIU 2012 · SCIENTIFIC REPORTS', big='FREESTYLE'),
    b('11:00 PM', 'room', '11 PM. You forget', 'to eat', place='desk', act='laptop', who='red', fx=['notes']),
    b(None, 'stat', 'Time warps.', 'Hours pass like minutes', src='CSIKSZENTMIHALYI 1990', big='TIME?'),
    b(None, 'brain', 'Mind-wandering', 'network goes quiet', src='DEFAULT MODE · RAICHLE 2001', region='dmn', label='DEFAULT MODE NETWORK'),
    b(None, 'meters', 'In a lab flow task,', 'the fear centre calmed', src='ULRICH 2014 · NEUROIMAGE', bars=[['AMYGDALA', .7, .35], ['LEFT INFERIOR FRONTAL', .35, .75]]),
    b(None, 'stat', 'One theory: the planner', 'takes a break', src='HYPOTHESIS · DIETRICH 2004', big='HYPOFRONTALITY', sub='a theory, not settled'),
    b(None, 'room', 'You stop noticing', 'the room', src='CSIKSZENTMIHALYI 1990', place='desk', act='laptop', who='red', fx=['dim']),
    b('1:30 AM', 'room', '1:30 AM. Your friend', 'walks in', place='desk', act='laptop', who='both'),
    b(None, 'room', '"It\'s 1:30??"', 'Felt like 20 minutes', place='desk', act='talk', who='both', cam='close'),
    b(None, 'room', 'Then a notification.', 'Flow breaks', place='desk', act='phone', who='red'),
    b(None, 'stat', "You can't force flow,", 'but you can set it up', src='CSIKSZENTMIHALYI 1990', big='GOAL + CHALLENGE'),
    b(None, 'notes', 'Clear goal, fast feedback,', 'just a bit too hard', src='CSIKSZENTMIHALYI 1990', text=['1. a clear goal', '2. fast feedback', '3. a bit too hard']),
    b('2:00 AM', 'room', '2 AM. The beat', 'is done', place='desk', act='laptop', who='red', fx=['notes', 'glow']),
    b(None, 'end', 'Next in the series:', 'what anaesthesia does'),
])

TOPICS['anesthesia'] = dict(kind='mind', title='What anaesthesia does to your brain', accent='#7fd1ff', next='panic', beats=[
    b('7:30 AM', 'room', 'What anaesthesia', 'does to your brain', place='ward', act='lie', who='blue', title=True),
    b(None, 'room', '7:30 AM. Surgery day.', 'Count back from 10', place='ward', act='lie', who='blue', cam='face'),
    b(None, 'stat', 'First shown in public', 'in 1846', src='ETHER · MORTON, MASS GENERAL 1846', big='1846'),
    b(None, 'molecule', 'A common one today:', 'propofol', src='FRANKS 2008 · NAT REV NEUROSCI', mol='propofol', label='PROPOFOL'),
    b(None, 'receptor', "It boosts the brain's", 'brake: GABA', src='FRANKS 2008 · NAT REV NEUROSCI', kind='channel', label='GABA-A RECEPTOR'),
    b(None, 'receptor', 'Chloride flows in.', 'Neurons go quiet', src='FRANKS 2008', kind='channel', open=True, label='CHLORIDE IN'),
    b('7:31 AM', 'room', "7:31. You don't", 'reach 7', place='ward', act='lie', who='blue', fx=['fade']),
    b(None, 'eeg', 'Brain waves turn', 'slow and huge', src='PURDON 2013 · PNAS', wave='delta', label='SLOW WAVES'),
    b(None, 'eeg', 'Plus a strong 10 Hz', 'rhythm up front', src='PURDON 2013 · PNAS', wave='alpha', label='FRONTAL ALPHA'),
    b(None, 'brain', 'Signals stop spreading', 'across the brain', src='CASALI 2013 · SCI TRANSL MED', region='all', net='break', label='CONNECTIVITY ↓'),
    b(None, 'stat', "The twist: it isn't", 'really sleep', src='BROWN, LYDIC & SCHIFF 2010 · NEJM', big='NOT SLEEP'),
    b(None, 'stat', "It's closer to a", 'reversible coma', src='BROWN, LYDIC & SCHIFF 2010 · NEJM', big='REVERSIBLE COMA'),
    b(None, 'room', 'For you,', 'no time passes', place='ward', act='lie', who='blue', fx=['dim']),
    b('8:15 AM', 'room', 'An anaesthetist watches', 'every heartbeat', src='MONITORING STANDARDS · AAGBI 2021', place='ward', act='stand', who='both'),
    b(None, 'meters', 'Monitors track', 'everything, live', src='AAGBI 2021', bars=[['HEART RATE', .5, .52], ['OXYGEN', .97, .97], ['BRAIN ACTIVITY', .8, .3]]),
    b(None, 'stat', 'Waking mid-surgery', 'is very rare', src='NAP5 · ROYAL COLLEGE OF ANAESTHETISTS 2014', big='1 IN 19,000', sub='reported accidental awareness'),
    b(None, 'stat', "We still don't fully", 'know why it works', src='BROWN, LYDIC & SCHIFF 2010', big='?'),
    b('9:10 AM', 'room', '9:10 AM. Drug off.', 'The brain reboots', place='ward', act='wake', who='blue'),
    b(None, 'eeg', 'The fast rhythms', 'come back', src='PURDON 2013 · PNAS', wave='return', label='EMERGENCE'),
    b(None, 'room', 'Groggy for a bit.', "Then you're back", place='ward', act='sit', who='both'),
    b(None, 'stat', 'Since 1846: surgery', 'without feeling it', big='1846 → NOW'),
    b(None, 'end', 'Next in the series:', 'a panic attack, explained'),
])

TOPICS['schizophrenia'] = dict(kind='mind', title='Inside the mind of someone with schizophrenia', accent='#9d8cff', next='panic', beats=[
    b('7:00 AM', 'room', 'Inside a mind with', 'schizophrenia', place='bedroom', act='sit', who='blue', title=True),
    b(None, 'stat', 'About 1 in 300', 'people worldwide', src='WHO 2022', big='24 MILLION'),
    b(None, 'stat', 'It is not a', '"split personality"', src='DSM-5 · APA 2013', big='NOT SPLIT'),
    b(None, 'room', '7 AM. A voice comments', 'on what you do', place='bedroom', act='sit', who='blue', fx=['voice']),
    b(None, 'brain', 'Speech areas fire', 'during the voices', src='MCGUIRE 1993 · LANCET', region='broca', label="SPEECH AREA (BROCA'S)"),
    b(None, 'meters', 'When you talk, your brain', 'turns down your own voice', src='COROLLARY DISCHARGE · FORD 2001', bars=[['YOUR OWN VOICE, AS HEARD', .8, .35]]),
    b(None, 'meters', 'In schizophrenia, that', 'dimmer is weaker', src='FORD 2001', bars=[['YOUR OWN VOICE, AS HEARD', .8, .7]]),
    b(None, 'room', 'Inner speech may sound', 'like someone else', src='THEORY · FORD & MATHALON 2004', place='bedroom', act='think', who='blue', fx=['voice']),
    b('9:00 AM', 'room', '9 AM. Breakfast with', 'your roommate', place='kitchen', act='sit', who='both'),
    b(None, 'room', 'A song on the radio', 'feels like a message', src='IDEAS OF REFERENCE · DSM-5', place='kitchen', act='sit', who='blue', fx=['notes']),
    b(None, 'molecule', 'Dopamine flags', 'what matters', src='SALIENCE · KAPUR 2003', mol='dopamine', label='DOPAMINE'),
    b(None, 'brain', 'Too much of it here', 'makes random things loud', src='HOWES & KAPUR 2009', region='striatum', label='STRIATUM'),
    b('1:00 PM', 'room', '1 PM. Thoughts get', 'harder to follow', src='DSM-5 · APA 2013', place='desk', act='read', who='blue', fx=['blur']),
    b(None, 'brain', 'The planning area', 'works less efficiently', src='WEINBERGER 1986', region='dlpfc', label='PREFRONTAL CORTEX'),
    b('4:00 PM', 'room', 'Some days: less energy,', 'less to say', src='NEGATIVE SYMPTOMS · DSM-5', place='couch', act='sit', who='blue', fx=['dim']),
    b(None, 'stat', 'It usually starts', 'late teens to early 30s', src='NIMH', big='16 → 30'),
    b(None, 'stat', 'Genes matter a lot,', 'but no single gene', src='TWIN STUDIES · SULLIVAN 2003', big='~80%', sub='heritability'),
    b('6:00 PM', 'room', '6 PM. Your roommate', 'sits with you', place='couch', act='comfort', who='both'),
    b(None, 'receptor', 'Medication damps', 'dopamine signalling', src='D2 BLOCKADE · HOWES & KAPUR 2009', kind='gpcr', mol='dopamine', block=True, label='D2 RECEPTOR'),
    b(None, 'stat', 'Therapy and family', 'support help too', src='NICE CG178 · 2014', big='CBT + FAMILY'),
    b(None, 'stat', 'The myth: dangerous.', 'The fact: more often in danger', src='TEPLIN 2005', big='MYTH'),
    b(None, 'stat', 'Far more likely to be', 'a victim of violence', src='TEPLIN 2005 · ARCH GEN PSYCHIATRY', big='VICTIMS'),
    b('10:00 PM', 'room', 'With treatment, symptoms', 'can ease a lot', src='NICE CG178 · 2014', place='couch', act='sit', who='both'),
    b(None, 'end', 'Next in the series:', 'a panic attack, explained'),
])

TOPICS['panic'] = dict(kind='mind', title='What a panic attack does to your body', accent='#ff5f6d', next='schizophrenia', beats=[
    b('2:00 PM', 'room', 'What a panic attack', 'does to your body', place='street', act='walk', who='red', title=True),
    b(None, 'room', '2 PM. Out of nowhere,', 'your heart pounds', place='street', act='panic', who='red', fx=['pulse']),
    b(None, 'stat', 'Over 1 in 4 people', 'have one at some point', src='NCS-R · KESSLER 2006', big='28%'),
    b(None, 'brain', 'An alarm fires', 'in the amygdala', src='LEDOUX 2000', region='amygdala', label='AMYGDALA'),
    b(None, 'meters', 'Adrenaline floods in:', 'fight or flight', src='CANNON 1915', bars=[['HEART RATE', .35, .95], ['BREATHING', .3, .9], ['DIGESTION', .6, .15]]),
    b(None, 'room', 'You breathe fast.', 'Hands tingle', src='SYMPTOMS · DSM-5', place='street', act='panic', who='red', fx=['pulse', 'blur'], cam='close'),
    b(None, 'meters', 'Fast breathing dumps CO₂:', 'dizzy, tingly', src='HYPOCAPNIA · LAFFEY & KAVANAGH 2002', bars=[['CO₂ IN THE BLOOD', .6, .25]]),
    b(None, 'room', 'It feels like', 'something is very wrong', place='street', act='panic', who='red', cam='face', face='panic'),
    b(None, 'stat', 'It peaks within', 'minutes', src='DSM-5 · APA 2013', big='MINUTES'),
    b(None, 'stat', 'One theory: a false', '"no air" alarm', src='KLEIN 1993', big='FALSE ALARM'),
    b(None, 'stat', 'Twist: people with no', 'amygdala can still panic', src='FEINSTEIN 2013 · NAT NEUROSCI', big='NO AMYGDALA'),
    b(None, 'brain', 'Panic can start', 'outside the fear centre', src='FEINSTEIN 2013', region='brainstem', label='BRAINSTEM'),
    b('2:03 PM', 'room', '2:03. Your friend', 'is there', place='street', act='comfort', who='both'),
    b(None, 'room', '"Breathe out slower', 'than you breathe in"', place='street', act='comfort', who='both', cam='close'),
    b(None, 'meters', 'Slow breathing', 'calms the heart', src='REVIEW · ZACCARO 2018', bars=[['HEART RATE', .95, .5], ['CALM (VAGAL TONE)', .2, .7]]),
    b(None, 'notes', 'Name it, breathe slow,', 'let it pass', src='NHS', text=['this is panic', 'breathe out slowly', 'let it peak and pass']),
    b('2:10 PM', 'room', "2:10. It's passing", 'on its own', place='street', act='stand', who='both'),
    b(None, 'stat', 'Feels deadly.', "Isn't dangerous", src='NHS', big='NOT DANGEROUS'),
    b(None, 'stat', 'First one? Get checked', 'to rule out other causes', src='NHS', big='SEE A DOCTOR'),
    b(None, 'stat', "Happens a lot? It's", 'very treatable', src='NICE CG113', big='CBT'),
    b('9:00 PM', 'room', '9 PM. Tired,', 'but okay', place='couch', act='sit', who='both'),
    b(None, 'end', 'Next in the series:', 'inside schizophrenia'),
])

# ------------------------------------------------------------------------------------------------ psychedelic science
# Education only. No doses, amounts, sources, preparation or "try it"; the risks are in every one.
TOPICS['lsd'] = dict(kind='drug', title='What LSD does to the brain', accent='#ff5fd2', next='psilocybin', beats=[
    b('7:00 PM', 'room', 'What LSD does', 'to the brain', place='couch', act='sit', who='both', fx=['glow'], title=True),
    b(None, 'stat', 'Discovered by accident', 'in 1943', src='ALBERT HOFMANN · BASEL 1943', big='1943'),
    b('8:00 PM', 'room', '8 PM. Colours', 'get louder', place='couch', act='sit', who='red', fx=['colour', 'breathe']),
    b(None, 'receptor', 'It acts on one serotonin', 'receptor: 5-HT2A', src='PRELLER 2017 · CURRENT BIOLOGY', kind='gpcr', mol='lsd', label='5-HT2A RECEPTOR'),
    b(None, 'receptor', 'Block that receptor', 'and the effects vanish', src='PRELLER 2017 · CURRENT BIOLOGY', kind='gpcr', mol='lsd', block=True, label='BLOCKED'),
    b('9:00 PM', 'room', '9 PM. The walls', 'seem to breathe', place='couch', act='sit', who='red', fx=['breathe', 'shapes']),
    b(None, 'brain', 'The visual cortex hears', 'from far more of the brain', src='FMRI · CARHART-HARRIS 2016 · PNAS', region='visual', net=True, label='VISUAL CORTEX'),
    b('10:30 PM', 'room', '10:30. A moving hand', 'leaves a smear', src='TRACERS · DUBOIS & VANRULLEN 2011', place='couch', act='wave', who='red', fx=['trail']),
    b(None, 'room', 'Music feels', 'much bigger', src='KAELEN 2015 · PSYCHOPHARMACOLOGY', place='couch', act='sit', who='both', fx=['notes']),
    b(None, 'brain', 'The sense of "me"', 'starts to blur', src='TAGLIAZUCCHI 2016 · CURRENT BIOLOGY', region='all', net=True, label='GLOBAL CONNECTIVITY ↑'),
    b('11:30 PM', 'stat', 'The catch: it might', 'not be LSD at all', big='?'),
    b(None, 'stat', 'NBOMes have been', 'sold as fake LSD', src='DEA 2013', big='25I-NBOMe'),
    b(None, 'stat', 'They have been', 'linked to deaths', src='DEA 2013', big='DEATHS'),
    b('12:30 AM', 'room', '12:30. One thought', 'spirals into fear', place='couch', act='panic', who='red', fx=['dim', 'breathe']),
    b(None, 'stat', 'Bad trips can mean', 'panic and risky acts', src='SAFETY GUIDELINES · JOHNSON 2008', big='BAD TRIP'),
    b(None, 'stat', 'Psychosis in the family?', 'Studies exclude you', src='JOHNSON 2008 · J PSYCHOPHARMACOL', big='EXCLUDED'),
    b(None, 'room', 'Mood, place and people', 'shape everything', src='SET AND SETTING · JOHNSON 2008', place='couch', act='comfort', who='both', fx=['dim']),
    b('2:00 AM', 'receptor', '2 AM. Why so long?', 'The receptor traps it', src='5-HT2B CRYSTAL STRUCTURE · WACKER 2017', kind='gpcr', mol='lsd', lid=True, label='A LOOP FOLDS OVER IT'),
    b(None, 'stat', 'The effects can last', 'half a day', src='PASSIE 2008 · CNS NEUROSCI THER', big='~12 H'),
    b('4:00 AM', 'room', "4 AM. Wired.", "Can't sleep", place='bedroom', act='lie', who='red', fx=['dim']),
    b(None, 'stat', 'Rarely, visuals return', 'for weeks or longer', src='HPPD · DSM-5', big='HPPD'),
    b(None, 'stat', "It's illegal in most", 'of the world', src='UN CONVENTION 1971', big='SCHEDULE I'),
    b('10:00 AM', 'room', '10 AM. Drained', 'for the whole day', place='kitchen', act='sit', who='red'),
    b(None, 'end', 'Next in the series:', 'what psilocybin does'),
])

TOPICS['psilocybin'] = dict(kind='drug', title='What psilocybin does to the brain', accent='#ffb14a', next='lsd', beats=[
    b('6:00 PM', 'room', 'What psilocybin does', 'to the brain', place='couch', act='sit', who='both', title=True),
    b(None, 'molecule', 'The body turns psilocybin', 'into psilocin', src='PASSIE 2002 · ADDICTION BIOLOGY', mol='psilocybin>psilocin', label='PSILOCYBIN → PSILOCIN'),
    b(None, 'molecule', 'Psilocin looks a lot', 'like serotonin', src='NICHOLS 2016 · PHARMACOL REV', mol='psilocin|serotonin', label='PSILOCIN · SEROTONIN'),
    b(None, 'receptor', 'It switches on', '5-HT2A receptors', src='VOLLENWEIDER 1998 · NEUROREPORT', kind='gpcr', mol='psilocin', label='5-HT2A RECEPTOR'),
    b('7:00 PM', 'room', '7 PM. The room', 'starts to shimmer', place='couch', act='sit', who='blue', fx=['breathe', 'colour']),
    b(None, 'room', 'Patterns crawl over', 'every surface', place='couch', act='sit', who='blue', fx=['shapes', 'breathe'], cam='close'),
    b(None, 'pattern', 'Those shapes match how', 'your V1 is wired', src='BRESSLOFF 2001 · PHIL TRANS R SOC B'),
    b(None, 'brain', 'Hubs of the "self"', 'network quiet down', src='FMRI · CARHART-HARRIS 2012 · PNAS', region='dmn', label='DEFAULT MODE HUBS ↓'),
    b(None, 'brain', "Areas that don't usually", 'talk start talking', src='PETRI 2014 · J R SOC INTERFACE', region='all', net=True, label='NEW CONNECTIONS'),
    b('8:30 PM', 'room', '8:30. Minutes feel', 'like hours', src='WITTMANN 2007 · J PSYCHOPHARMACOL', place='couch', act='sit', who='blue', fx=['trail']),
    b(None, 'room', 'Everything feels', 'deeply meaningful', place='couch', act='sit', who='both'),
    b('9:40 PM', 'notes', '9:40. You write', 'a note to self', text=['note to self:', 'the couch is', 'a planet']),
    b(None, 'stat', 'Feeling of insight', "isn't proof of insight", big='FEELING ≠ FACT'),
    b('10:00 PM', 'room', '10 PM. It turns.', 'Dread', place='couch', act='panic', who='blue', fx=['dim', 'breathe']),
    b(None, 'stat', 'In one survey, 39% said', 'among their hardest ever', src='CARBONARO 2016 · J PSYCHOPHARMACOL', big='39%', sub='one of the 5 most challenging experiences of their life'),
    b(None, 'stat', 'About 1 in 10 put', 'themselves or others at risk', src='CARBONARO 2016', big='~11%'),
    b(None, 'stat', 'Psychosis in the family?', 'Studies exclude you', src='SAFETY GUIDELINES · JOHNSON 2008', big='EXCLUDED'),
    b(None, 'room', 'In studies: screening,', 'and a sober person there', src='JOHNSON 2008 · J PSYCHOPHARMACOL', place='couch', act='comfort', who='both'),
    b(None, 'stat', "It's illegal in most", 'of the world', src='UN CONVENTION 1971', big='SCHEDULE I'),
    b('1:00 AM', 'room', '1 AM. It fades.', 'Wiped out', place='couch', act='sit', who='blue', fx=['dim']),
    b('9:00 AM', 'notes', '9 AM. The note', 'still says it', text=['note to self:', 'the couch is', 'a planet']),
    b(None, 'end', 'Next in the series:', 'what LSD does'),
])

# ------------------------------------------------------------------------------------------------ science mysteries
# kind 'mystery' (2026-12-20, after a go.micro reel: the shape only): "why does X happen", told as a case with three
# steps along the top (`steps`) that tick to SOLVED (`solve=k`) or stay an honest HYPOTHESIS (`hyp=k`), molecules
# that assemble with a snap (molecule snap=True), an enzyme as a soft blob (scene enzyme), a twist card (scene
# twist), a hypothesis stamp where the science is unsettled (scene stamp) and a callback at the end. No drug kind:
# everyday chemistry and biology. The mushroom one is the chemistry of bluing only (no use, no species, no
# finding or eating them; tests/test_mind.py holds its word rules). Claims I was not sure of were left out.
TOPICS['onion'] = dict(kind='mystery', title='Why onions make you cry', accent='#c98cff', next='apple',
                       question='WHY DO ONIONS MAKE YOU CRY?', steps=['THE CUT', 'TWO ENZYMES', 'THE TEARS'], beats=[
    b('6:00 PM', 'room', 'Why onions', 'make you cry', place='kitchen', act='stand', who='red', title=True),
    b(None, 'room', '6 PM. Chopping an onion.', 'Eyes start to sting', place='kitchen', act='stand', who='red', cam='close'),
    b(None, 'room', 'Your friend walks in.', "Now they're tearing up", place='kitchen', act='talk', who='both'),
    b(None, 'stat', 'A whole onion keeps', 'its chemicals apart', src='IMAI 2002 · NATURE', big='KEPT APART', sub='sulfur compounds here, an enzyme there'),
    b(None, 'room', 'The knife breaks cells', 'and they mix', src='IMAI 2002 · NATURE', place='kitchen', act='stand', who='red', cam='close', solve=1),
    b(None, 'enzyme', 'Enzyme 1 cuts up', 'a sulfur molecule', src='ALLIINASE · IMAI 2002 · NATURE', label='ALLIINASE', cut=True),
    b(None, 'enzyme', 'Enzyme 2 turns the piece', 'into a tear gas', src='LF SYNTHASE · IMAI 2002 · NATURE', label='LF SYNTHASE', make='propanethial', solve=2),
    b(None, 'molecule', 'Meet the gas:', 'propanethial S-oxide', src='IMAI 2002 · NATURE', mol='propanethial', snap=True, label='SYN-PROPANETHIAL S-OXIDE'),
    b('6:02 PM', 'room', 'It drifts up', 'into your eyes', src='IMAI 2002 · NATURE', place='kitchen', act='stand', who='red', fx=['blur'], cam='face'),
    b(None, 'brain', 'Eye nerves fire and', 'switch the tears on', src="REFLEX TEARS · ADLER'S PHYSIOLOGY OF THE EYE", region='brainstem', label='TEAR REFLEX', solve=3),
    b(None, 'meters', 'Tears dilute and', 'wash the gas away', src="ADLER'S PHYSIOLOGY OF THE EYE", bars=[['GAS ON THE EYE', .9, .25], ['TEARS', .15, .9]]),
    b(None, 'twist', 'Twist: the tear gas', 'has its own enzyme', src='IMAI 2002 · NATURE', big='ENZYME 2', sub='found in 2002'),
    b(None, 'stat', 'Before 2002, chemists', 'thought it just happened', src='IMAI 2002 · NATURE', big='2002'),
    b('6:10 PM', 'room', 'Garlic skips enzyme 2,', "so it doesn't sting", src='IMAI 2002 · NATURE', place='kitchen', act='talk', who='both'),
    b(None, 'molecule', 'Garlic makes', 'allicin instead', src='CAVALLITO & BAILEY 1944 · JACS', mol='allicin', snap=True, label='ALLICIN'),
    b(None, 'stat', 'Switch enzyme 2 off', 'and the tears stop', src='EADY 2008 · PLANT PHYSIOLOGY', big='TEARLESS', sub='a lab onion with that gene silenced'),
    b(None, 'stamp', 'Why onions do this?', 'Most likely defence', src='BLOCK 2010 · GARLIC AND OTHER ALLIUMS', big='HYPOTHESIS', sub='a chemical defence against animals'),
    b('6:20 PM', 'room', '6:20. Onion done.', 'Eyes clearing up', place='kitchen', act='sit', who='both'),
    b(None, 'room', 'Your friend:', '"so it fights back?"', place='kitchen', act='talk', who='both', cam='close'),
    b('7:00 PM', 'room', '7 PM. Dinner.', 'Worth every tear', place='kitchen', act='sit', who='both', fx=['glow']),
    b(None, 'stat', 'Cut, enzymes, gas,', 'tears. Solved', big='SOLVED'),
    b(None, 'end', 'Next in the series:', 'why cut apples go brown'),
])

TOPICS['apple'] = dict(kind='mystery', title='Why cut apples go brown', accent='#ffb347', next='pepper',
                       question='WHY DO CUT APPLES GO BROWN?', steps=['THE CUT', 'THE ENZYME', 'THE BROWN'], beats=[
    b('12:30 PM', 'room', 'Why cut apples', 'go brown', place='kitchen', act='sit', who='blue', title=True),
    b(None, 'room', '12:30. Half an apple', 'left on the table', place='kitchen', act='sit', who='blue'),
    b('12:50 PM', 'room', '20 minutes later:', "it's going brown", place='kitchen', act='talk', who='both', cam='close'),
    b(None, 'stat', 'Not rot, not mould.', 'Chemistry', src='MAYER 2006 · PHYTOCHEMISTRY', big='NOT ROT'),
    b(None, 'room', 'Cutting breaks open', "the apple's cells", src='MAYER 2006 · PHYTOCHEMISTRY', place='kitchen', act='sit', who='blue', cam='close', solve=1),
    b(None, 'molecule', 'Apples hold polyphenols', '(here, the simplest)', src='MAYER 2006 · PHYTOCHEMISTRY', mol='catechol', snap=True, label='CATECHOL · A SIMPLE POLYPHENOL'),
    b(None, 'enzyme', 'An enzyme, PPO,', 'grabs them', src='MAYER 2006 · PHYTOCHEMISTRY', mol='catechol', label='POLYPHENOL OXIDASE'),
    b(None, 'meters', 'It needs oxygen', 'from the air', src="FENNEMA'S FOOD CHEMISTRY", bars=[['OXYGEN', .15, .9], ['BROWNING', .1, .8]], solve=2),
    b(None, 'molecule', 'Oxygen turns them', 'into quinones', src="FENNEMA'S FOOD CHEMISTRY", mol='catechol>quinone', label='O-QUINONE'),
    b(None, 'molecule', 'Quinones link up', 'into brown pigment', src="FENNEMA'S FOOD CHEMISTRY", mol='quinone', chain=6, tint='#8a5a2a', label='BROWN PIGMENT', solve=3),
    b(None, 'stat', 'The enzyme has', 'copper at its heart', src='MAYER 2006 · PHYTOCHEMISTRY', big='Cu'),
    b('1:00 PM', 'room', 'Your friend squeezes', 'lemon on the other half', place='kitchen', act='talk', who='both'),
    b(None, 'meters', 'Acid slows the enzyme.', 'Vitamin C undoes it', src="FENNEMA'S FOOD CHEMISTRY", bars=[['ENZYME SPEED', .9, .25], ['QUINONES', .8, .15]]),
    b(None, 'room', 'Water works too:', 'it keeps oxygen out', src="FENNEMA'S FOOD CHEMISTRY", place='kitchen', act='sit', who='blue'),
    b(None, 'twist', 'Twist: tea makers', 'want this reaction', src='HARBOWY & BALENTINE 1997', big='BLACK TEA', sub='its colour comes from the same kind of enzyme'),
    b(None, 'stat', 'The same trick browns', 'bananas and avocados', src='MAYER 2006 · PHYTOCHEMISTRY', big='PPO'),
    b(None, 'stat', 'An apple bred not', 'to brown: approved 2015', src='NON-BROWNING APPLE · USDA 2015', big='2015', sub='its PPO genes turned down'),
    b(None, 'stamp', 'Why plants make PPO?', 'Still being worked out', src='MAYER 2006 · PHYTOCHEMISTRY', big='HYPOTHESIS', sub='maybe a defence against insects and germs'),
    b('1:30 PM', 'room', 'The lemon half:', 'still pale', place='kitchen', act='sit', who='both', cam='close'),
    b(None, 'room', 'The other half: brown,', 'but fine to eat', src="FENNEMA'S FOOD CHEMISTRY", place='kitchen', act='sit', who='blue'),
    b(None, 'stat', 'Cut, enzyme, oxygen,', 'brown. Solved', big='SOLVED'),
    b(None, 'end', 'Next in the series:', 'why hot peppers burn'),
])

TOPICS['pepper'] = dict(kind='mystery', title='Why hot peppers burn', accent='#ff5a3c', next='firefly',
                        question='WHY DO HOT PEPPERS BURN?', steps=['THE MOLECULE', 'THE SENSOR', 'THE TRICK'], beats=[
    b('7:30 PM', 'room', 'Why hot peppers', 'burn', place='kitchen', act='sit', who='blue', title=True),
    b(None, 'room', '7:30. Taco night.', 'One bite of chilli', place='kitchen', act='sit', who='blue'),
    b(None, 'room', 'Your mouth is on fire.', 'Nothing is hot', place='kitchen', act='panic', who='blue', cam='face'),
    b(None, 'molecule', 'The culprit:', 'capsaicin', src='NELSON 1919 · JACS', mol='capsaicin', snap=True, label='CAPSAICIN', solve=1),
    b(None, 'stat', 'Not the seeds: most', 'is in the pale ribs', src='BOSLAND & VOTAVA · PEPPERS', big='THE RIBS'),
    b(None, 'receptor', 'It docks on TRPV1,', 'a heat sensor', src='CATERINA 1997 · NATURE', kind='channel', mol='capsaicin', open=True, label='TRPV1', solve=2),
    b(None, 'meters', 'TRPV1 normally opens', 'above about 43 °C', src='CATERINA 1997 · NATURE', bars=[['TEMPERATURE', .3, .85], ['TRPV1 OPEN', .05, .9]]),
    b(None, 'brain', 'So your brain reads', '"burning"', src='CATERINA 1997 · NATURE', region='touch', label='HEAT + PAIN SIGNAL', solve=3),
    b(None, 'stat', 'The fire is a', 'false heat alarm', src='CATERINA 1997 · NATURE', big='NO FLAME'),
    b(None, 'stat', 'Measured since 1912:', 'the Scoville scale', src='SCOVILLE 1912', big='SHU'),
    b('7:40 PM', 'room', 'Gulps water.', 'Barely helps', src='NOLDEN 2019 · PHYSIOL BEHAV', place='kitchen', act='panic', who='blue', fx=['pulse']),
    b(None, 'meters', 'In a test, milk', 'cooled it best', src='NOLDEN 2019 · PHYSIOL BEHAV', bars=[['MILK', .1, .85], ['WATER', .1, .3]]),
    b(None, 'room', 'Your friend hands', 'over some milk', place='kitchen', act='comfort', who='both'),
    b(None, 'twist', "Twist: birds can't", 'feel it at all', src='JORDT & JULIUS 2002 · CELL', big='BIRDS: 0', sub='their TRPV1 ignores capsaicin'),
    b(None, 'stat', 'Birds spread chilli', 'seeds far and wide', src='TEWKSBURY & NABHAN 2001 · NATURE', big='SEEDS'),
    b(None, 'stamp', 'Or the burn fights fungi.', 'Maybe both', src='TEWKSBURY 2008 · PNAS', big='HYPOTHESIS', sub='why peppers evolved it is still debated'),
    b(None, 'stat', 'Doctors use it too:', 'patches for nerve pain', src='CAPSAICIN PATCH · FDA 2009', big='PATCH'),
    b(None, 'stat', 'Finding the sensor won', 'a Nobel Prize', src='NOBEL PRIZE 2021 · DAVID JULIUS', big='2021'),
    b('7:50 PM', 'room', '7:50. The fire', 'fades on its own', place='kitchen', act='sit', who='both'),
    b('8:00 PM', 'room', 'Second taco?', 'Obviously', place='kitchen', act='sit', who='blue', fx=['glow']),
    b(None, 'stat', 'Capsaicin + TRPV1', '= fake heat. Solved', big='SOLVED'),
    b(None, 'end', 'Next in the series:', 'how fireflies glow'),
])

TOPICS['firefly'] = dict(kind='mystery', title='How fireflies make light', accent='#c6ff4a', next='sunsneeze',
                         question='HOW DO FIREFLIES MAKE LIGHT?', steps=['THE FUEL', 'THE SPARK', 'THE SWITCH'], beats=[
    b('9:00 PM', 'room', 'How fireflies', 'make light', place='street', act='walk', who='both', fx=['fireflies'], title=True),
    b(None, 'room', '9 PM. A summer field.', 'Tiny lights blink', place='street', act='stand', who='both', fx=['fireflies']),
    b(None, 'stat', "They're beetles,", 'not flies', src='SMITHSONIAN · LAMPYRIDAE', big='BEETLES'),
    b(None, 'molecule', 'The fuel:', 'luciferin', src='WHITE, MCCAPRA & FIELD 1961 · JACS', mol='luciferin', snap=True, label='D-LUCIFERIN', solve=1),
    b(None, 'enzyme', 'The enzyme,', 'luciferase, grabs it', src='DUBOIS 1885', mol='luciferin', label='LUCIFERASE'),
    b(None, 'meters', 'Add ATP and oxygen:', 'light comes out', src='MCELROY 1947 · PNAS', bars=[['ATP', .1, .8], ['OXYGEN', .1, .8], ['LIGHT', 0, .95]], solve=2),
    b(None, 'stat', 'Almost no heat:', '"cold light"', src='ANDO 2008 · NATURE PHOTONICS', big='COLD LIGHT'),
    b(None, 'twist', 'Twist: the textbook', 'number was wrong', src='SELIGER & MCELROY 1960', big='88%?', sub='the old figure for photons per reaction'),
    b(None, 'stat', 'Measured again in 2008:', 'about 41%', src='ANDO 2008 · NATURE PHOTONICS', big='41%', sub='of reactions give off a photon'),
    b('9:20 PM', 'room', 'Each blink pattern', "is a species' code", src='LLOYD 1966', place='street', act='stand', who='both', fx=['fireflies']),
    b(None, 'notes', 'Males flash, females', 'answer after a pause', src='LLOYD 1966', text=['male: flash . . . flash', 'female: (pause) flash', '= same species']),
    b(None, 'stat', 'How does it switch', 'on and off so fast?', big='?'),
    b(None, 'meters', 'Nitric oxide opens', 'the oxygen supply', src='TRIMMER 2001 · SCIENCE', bars=[['NITRIC OXIDE', .1, .85], ['OXYGEN TO LANTERN', .1, .85], ['FLASH', 0, .95]], hyp=3),
    b(None, 'stamp', 'The flash switch:', 'a leading model', src='TRIMMER 2001 · SCIENCE', big='HYPOTHESIS', sub='the details are still argued over'),
    b(None, 'stat', 'Some females copy', "another species' code", src='LLOYD 1965 · SCIENCE', big='FAKE SIGNAL', sub='then eat the males who answer'),
    b('9:40 PM', 'room', 'Some kinds blink', 'all in sync', src='MOISEFF & COPELAND 2010 · SCIENCE', place='street', act='stand', who='both', fx=['fireflies'], cam='close'),
    b(None, 'stat', 'Labs borrow the gene', 'to make cells glow', src='DE WET 1987 · MOL CELL BIOL', big='LUC'),
    b('10:00 PM', 'room', '10 PM. The field', 'goes quiet', place='street', act='stand', who='both', fx=['fireflies', 'dim']),
    b(None, 'room', 'Street lights drown', 'out their signals', src='LEWIS 2020 · BIOSCIENCE', place='street', act='walk', who='both'),
    b(None, 'room', 'Your friend:', '"chemistry, but cute"', place='street', act='talk', who='both', cam='close'),
    b(None, 'stat', 'Fuel + enzyme + O₂', '= light. Solved', big='SOLVED'),
    b(None, 'end', 'Next in the series:', 'why some sneeze at the sun'),
])

TOPICS['sunsneeze'] = dict(kind='mystery', title='Why some people sneeze at the sun', accent='#ffd23f', next='brainfreeze',
                           question='WHY DO SOME PEOPLE SNEEZE AT THE SUN?', steps=['THE LIGHT', 'THE WIRING', 'THE GENES'], beats=[
    b('8:00 AM', 'room', 'Why some people', 'sneeze at the sun', place='street', act='walk', who='red', title=True),
    b('8:01 AM', 'room', '8 AM. Out the door,', 'into bright sun', place='street', act='walk', who='red'),
    b(None, 'room', 'Achoo.', 'Then achoo again', place='street', act='sneeze', who='red', cam='close'),
    b(None, 'room', 'Not a cold.', 'It happens every time', place='street', act='think', who='red'),
    b(None, 'stat', 'It even has', 'a joke name', src='COLLIE 1978', big='ACHOO', sub='"autosomal dominant compelling helio-ophthalmic outburst"'),
    b(None, 'stat', 'Ancient Greeks', 'asked about it', src='ARISTOTELIAN PROBLEMS', big='~300 BC'),
    b(None, 'room', 'In 1627, Bacon shut', 'his eyes in the sun', src='BACON · SYLVA SYLVARUM', place='street', act='stand', who='red', cam='face'),
    b(None, 'stat', 'No sneeze. So it', 'starts at the eyes', src='BACON · SYLVA SYLVARUM', big='THE EYES', solve=1),
    b(None, 'meters', 'A sudden change', 'sets it off', src='SONGU & CINGI 2009', bars=[['DARK → BRIGHT', .1, .95], ['SNEEZE CHANCE', .1, .8]]),
    b(None, 'brain', 'Light travels in', 'by the optic nerve', src='SONGU & CINGI 2009', region='visual', label='OPTIC NERVE → VISION'),
    b(None, 'brain', 'Sneezes travel on', 'the trigeminal nerve', src='SONGU & CINGI 2009', region='brainstem', label='TRIGEMINAL → SNEEZE CENTRE'),
    b(None, 'brain', 'The idea: the signals', 'cross in the brainstem', src='SONGU & CINGI 2009', region='brainstem', net=True, label='CROSSED WIRES?', hyp=2),
    b(None, 'stamp', 'Crossed wires:', 'still a hypothesis', src='SONGU & CINGI 2009', big='HYPOTHESIS', sub='nobody has traced the exact path'),
    b(None, 'eeg', "Sneezers' visual cortex", 'reacts more to light', src='LANGER 2010 · PLOS ONE', wave='gamma', label='VISUAL CORTEX'),
    b('8:05 AM', 'room', 'Your friend:', '"never happens to me"', place='street', act='talk', who='both'),
    b(None, 'stat', 'It runs in families:', 'one parent can pass it', src='COLLIE 1978', big='FAMILIES', solve=3),
    b(None, 'stat', 'A 2010 study tied it', 'to spots in our DNA', src='ERIKSSON 2010 · PLOS GENETICS', big='DNA'),
    b(None, 'twist', 'Twist: it worries', 'fighter pilots', src='BREITENBACH 1993 · MIL MED', big='PILOTS', sub='a sneeze at the wrong moment'),
    b('8:10 AM', 'room', 'Sunglasses on.', 'Walk resumes', place='street', act='walk', who='both'),
    b(None, 'room', 'A harmless quirk.', 'Just bright light', src='SONGU & CINGI 2009', place='street', act='stand', who='both', cam='close'),
    b(None, 'stat', 'Light, crossed wires?', 'Mostly solved', big='MOSTLY SOLVED'),
    b(None, 'end', 'Next in the series:', 'why we get brain freeze'),
])

TOPICS['brainfreeze'] = dict(kind='mystery', title='Why we get brain freeze', accent='#7fe3ff', next='bluing',
                             question='WHAT IS BRAIN FREEZE?', steps=['THE COLD', 'THE ARTERY', 'THE NERVE'], beats=[
    b('3:00 PM', 'room', 'Why we get', 'brain freeze', place='street', act='walk', who='red', title=True),
    b(None, 'room', '3 PM. Ice cream.', 'Big, fast bites', place='street', act='walk', who='red'),
    b(None, 'room', 'A stab of pain', 'behind the forehead', place='street', act='panic', who='red', cam='face'),
    b(None, 'room', 'Your friend laughs.', 'Then it hits them too', place='street', act='talk', who='both'),
    b(None, 'stat', 'Doctors call it a', '"cold-stimulus headache"', src='ICHD-3 · IHS 2018', big='BRAIN FREEZE'),
    b(None, 'room', 'Cold hits the roof of', 'your mouth and throat', src='ICHD-3 · IHS 2018', place='street', act='stand', who='red', cam='close', solve=1),
    b(None, 'meters', 'In one study, an artery', 'widened fast', src='SERRADOR 2012 · FASEB J', bars=[['ANTERIOR CEREBRAL ARTERY', .3, .9], ['PAIN', .1, .85]]),
    b(None, 'brain', 'More blood rushes', 'to the front', src='SERRADOR 2012 · FASEB J', region='mpfc', label='ANTERIOR CEREBRAL ARTERY', hyp=2),
    b(None, 'meters', 'As the artery narrowed', 'again, pain faded', src='SERRADOR 2012 · FASEB J', bars=[['ARTERY WIDTH', .9, .4], ['PAIN', .85, .1]]),
    b(None, 'stamp', 'The artery idea:', 'small studies so far', src='SERRADOR 2012 · FASEB J', big='HYPOTHESIS', sub='a handful of volunteers'),
    b(None, 'brain', 'One nerve serves your', 'palate and forehead', src="GRAY'S ANATOMY", region='brainstem', label='TRIGEMINAL NERVE'),
    b(None, 'stat', 'So the pain gets', 'filed under forehead', src="REFERRED PAIN · GRAY'S ANATOMY", big='REFERRED PAIN', solve=3),
    b(None, 'twist', "Twist: the brain can't", 'feel pain itself', src='RAY & WOLFF 1940 · ARCH SURG', big='NO PAIN SENSORS', sub='the ache comes from vessels and linings'),
    b('3:05 PM', 'room', 'It fades once', 'the cold is gone', src='ICHD-3 · IHS 2018', place='street', act='stand', who='both'),
    b(None, 'meters', 'In a trial, fast eaters', 'got it more often', src='KACZOROWSKI 2002 · BMJ', bars=[['FAST EATERS', .05, .27], ['SLOW EATERS', .05, .13]]),
    b(None, 'stat', 'More common in people', 'with migraine', src='MATTSSON 2001 · CEPHALALGIA', big='MIGRAINE'),
    b('3:10 PM', 'room', 'Second cone.', 'Slower this time', place='street', act='walk', who='both'),
    b(None, 'stat', 'By definition it', 'goes away by itself', src='ICHD-3 · IHS 2018', big='SHORT'),
    b('3:20 PM', 'room', '3:20. Cone done.', 'No freeze', place='street', act='stand', who='both', fx=['glow']),
    b(None, 'room', 'Your friend:', '"so, eat slower"', place='street', act='talk', who='both', cam='close'),
    b(None, 'stat', 'Cold palate, nerve', 'alarm. Mostly solved', big='MOSTLY SOLVED'),
    b(None, 'end', 'Next in the series:', 'why some mushrooms go blue'),
])

# The chemistry of bluing only: no names that sell it, no use, no species, nothing about finding or eating them.
TOPICS['bluing'] = dict(kind='mystery', title='Why some mushrooms bruise blue', accent='#4a8cff', next='onion',
                        question='WHY DO SOME MUSHROOMS BRUISE BLUE?', steps=['THE SNIP', 'THE LINK', 'THE BLUE'], beats=[
    b('4:00 PM', 'room', 'Why some mushrooms', 'bruise blue', place='desk', act='laptop', who='blue', title=True),
    b(None, 'room', '4 PM. A chemistry paper', 'with a blue photo', place='desk', act='laptop', who='blue', cam='close'),
    b(None, 'stat', 'Some mushrooms turn', 'blue when damaged', src='LENZ 2020 · ANGEW CHEM', big='BLUE', sub='after a bruise or a cut'),
    b(None, 'stat', 'The enzymes behind it:', 'shown in 2020', src='LENZ 2020 · ANGEW CHEM', big='2020'),
    b(None, 'room', "The paper's from a", 'lab in Jena, Germany', src='LENZ 2020 · ANGEW CHEM', place='desk', act='read', who='blue'),
    b(None, 'molecule', 'The cells store', 'psilocybin', src='LENZ 2020 · ANGEW CHEM', mol='psilocybin', snap=True, label='PSILOCYBIN · WITH A PHOSPHATE'),
    b('4:10 PM', 'room', 'A bruise breaks', 'the cells open', src='LENZ 2020 · ANGEW CHEM', place='desk', act='laptop', who='blue'),
    b(None, 'enzyme', 'Enzyme 1 snips off', 'the phosphate', src='PSIP · LENZ 2020 · ANGEW CHEM', mol='psilocybin', cut=True, label='PHOSPHATASE (PSIP)', solve=1),
    b(None, 'molecule', 'Left behind:', 'psilocin', src='LENZ 2020 · ANGEW CHEM', mol='psilocybin>psilocin', label='PSILOCIN'),
    b(None, 'enzyme', 'Enzyme 2 uses oxygen', 'to link them up', src='PSIL · LENZ 2020 · ANGEW CHEM', mol='psilocin', label='LACCASE (PSIL)', solve=2),
    b(None, 'molecule', 'They join into', 'long chains', src='LENZ 2020 · ANGEW CHEM', mol='psilocin', chain=6, tint='#2f5bff', label='LINKED CHAINS'),
    b(None, 'stat', 'The chains look', 'deep blue', src='LENZ 2020 · ANGEW CHEM', big='BLUE', solve=3),
    b(None, 'room', 'Your friend:', '"like a bruised apple?"', place='desk', act='talk', who='both'),
    b(None, 'twist', 'Twist: kind of. Injury,', 'enzyme, oxygen, colour', src='MAYER 2006 · PHYTOCHEMISTRY', big='SAME IDEA', sub='apples go brown, these go blue'),
    b(None, 'stat', 'Other blue-bruising', 'fungi use other chemistry', src='GILL & STEGLICH 1987', big='NOT ALL THE SAME', sub='a different molecule, variegatic acid'),
    b(None, 'stamp', 'Why do it at all?', 'Maybe a defence', src='LENZ 2020 · ANGEW CHEM', big='HYPOTHESIS', sub='nobody has shown what the blue is for'),
    b(None, 'notes', 'Lab notes:', 'three steps to blue', src='LENZ 2020 · ANGEW CHEM', text=['1. phosphate snipped off', '2. oxygen links them', '3. chains = blue']),
    b('4:30 PM', 'room', 'Colour never tells', 'you what a mushroom is', place='desk', act='talk', who='both', cam='close'),
    b(None, 'room', 'Some wild mushrooms', 'are deadly', place='desk', act='think', who='blue'),
    b('5:00 PM', 'room', 'Paper closed.', 'One mystery down', place='desk', act='laptop', who='blue', fx=['glow']),
    b(None, 'stat', 'Snip, link, oxygen,', 'blue. Solved', big='SOLVED'),
    b(None, 'end', 'Next in the series:', 'why onions make you cry'),
])

KINDS = ('mind', 'drug', 'mystery')


def of_kind(kind):
    return sorted(k for k, t in TOPICS.items() if t['kind'] == kind)
