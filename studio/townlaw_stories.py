"""The town-law stories (style `townlaw`, what.if.town). How to write one, from the videos that carry (docs/brain/research/
what-if-town.md section 10):

1. "In this town, ..." and one rule, finished in under four seconds, that needs no second sentence. Show it while it is said.
2. Two people living with it, one joke each, somewhere else each time.
3. One kid it goes wrong for, through something he can't help (a hiccup, a yawn, a crush).
4. Every way of fixing it makes it worse, for more people each time.
   Some stories are about the music (Dylan, 2026-12-23: "it becomes important to the plot"): there the record is the rule. Pick the
   moment in the stems first (a stop, an entry, an end), check that it can be heard, and write to it. No lyrics on screen, the
   title once, as a thing in the story, never as an advert.
5. The whole town pays. A place nobody would have guessed from line 1.
6. "Everybody except ...": the one the rule never touched, on screen from the first second.
7. The last sound is the first picture again.

A beat: (who, text, shots, extra). who: n the narrator (Red), red, blue, crowd. *word* = yellow. shots: [(action, share of the
beat, {data})], actions in animkit/skills/blox/law_actions.js. extra: say (what the voice reads, with [directions]), on (this beat
starts on the song's next beat), pause (seconds of quiet before it), hold (seconds after it), big (a one-word shout on
screen), hud ((small line, big line), seconds into the beat), sfx [(sound, seconds into the beat, gain)]."""


def feet(n):
    """Jump n is twice jump n - 1 and jump 1 is one foot: 2^(n-1) feet, in miles from ten miles up."""
    f = 2 ** (n - 1)
    return '%s FT' % format(f, ',') if f == 1 or f < 52800 else '%s MILES' % format(round(f / 5280), ',')


def J(n, at=0.0): return (('JUMP %d' % n, feet(n)), at)


def E(x=0.0): return ('end', x)                     # x seconds after the last word of the beat, where a plain number counts from its start


def HIC(**k): return dict(dict(say='Hic!', big=1, on=.26), **k)


STORIES = {
    # The song is the rule. Myth of Sisyphus: the drums stop at 113.12 s (about 30 dB down), a roll of eight comes back at 126.04 and the
    # whole kit lands at 127.17. `song` ties a story to its track, `cue` says where those three moments are, `gap` starts a beat
    # that many seconds after the last hit (before that the beats run up to it, and the window of the song follows from them)
    'drummer': dict(song='myth-of-sisyphus', cue=(113.12, 126.04, 127.17), duck=-9.0, beats=[
        ('n', "In this town, the ground only exists while my brother plays the *drums*.", [('build', 1, {})], {}),
        ('n', "So he's never had a day *off*.", [('party', 1, {})], {}),
        ('n', "He drummed through *school*.", [('lesson', 1, {})], {}),
        ('n', "He drummed through the *dentist*.", [('dentist', 1, {})], {}),
        ('n', "He hasn't slept since he was *six*.", [('awake', 1, {})], {}),
        ('n', "So I wrote him a song with a *quiet part*.", [('sheet', 1, {})], dict(hold=.25)),
        ('n', "I didn't tell *anyone*.", [('secret', 1, {})], dict(say="[deadpan] I didn't tell anyone.", hold=.3)),
        ('n', "Twelve *seconds*.", [('gone', 1, {})], dict(gap=1.55, say='[deadpan] Twelve seconds.', sfx=[('whoosh', -.2, .5)])),
        ('n', "Everybody screamed for about *three*.", [('fall', .5, {}), ('fall', .5, dict(calm=1))], dict(gap=3.3)),
        ('n', "But Blue was finally *asleep*.", [('asleep', 1, {})], dict(gap=6.3)),
        ('n', "And then he wouldn't wake *up*.", [('wake', 1, {})], dict(gap=9.3)),
        ('red', "Blue! *Blue*!", [('wake', 1, {})], dict(gap=11.35, until=12.86)),
        ('n', "", [('roll', 1, {})], dict(gap=12.86, until=15.0, mute=1)),
        ('n', "Now he plays it in his *sleep*.", [('sleeping', 1, {})], dict(hold=.5)),
        ('blue', "...*Again*?", [('again', 1, dict(ev=9))], dict(hold=.25)),
        ('crowd', "NO!", [('again', 1, dict(ev=0))], dict(big=1, hold=.35)),
    ]),
    # 2^31 feet is 406,720 miles: jump 32 is the first that gets past the Moon (238,900 miles away on average). Jump 17 is
    # 65,536 feet: an airliner is at about 35,000
    'hiccups': dict(beats=[
        ('n', "In this town, every jump goes *twice as high* as your last one.", [('hops', 1, dict(ft=[1, 2, 4, 8, 16, 32]))], {}),
        ('n', "So my mom quit at *nine*.", [('mom', 1, {})], {}),
        ('n', "Our basketball team has never *scored*.", [('gym', 1, {})], dict(sfx=[('tick', .5), ('tick', 1.0), ('tick', 1.5)])),
        ('n', "I was on nine too. Then I got the *hiccups*.", [('bed', 1, dict(ev=E(-.4)))], dict(sfx=[('pop', E(-.4), .9)])),
        ('red', "Hic!", [('hic', .46, {'in': 'bedroom', 'ev': .26}), ('roof', .54, {})], HIC(hold=1.0, hud=J(10, .26), sfx=[('hic', 0), ('boing', .26), ('crash', .46), ('whoosh', .8)])),
        ('n', "The doctor told me to hold my *breath*.", [('breath', 1, {})], {}),
        ('red', "Hic!", [('hic', 1, {'in': 'doctor', 'ev': .26})], HIC(hold=.85, hud=J(11, .26), sfx=[('hic', 0), ('boing', .26), ('crash', .46), ('thud', 1.0)])),
        ('n', "So the whole town tried to *scare* it out of me.", [('sneak', 1, {})], {}),
        ('crowd', "BOO!", [('boo', 1, dict(ev=.52))], dict(big=1, on=.52, hold=.75, hud=J(12, .52), sfx=[('hit', 0, .5), ('boing', .52), ('whoosh', .6)])),
        ('n', "That is *also* a jump.", [('deadpan', 1, {})], dict(say='[deadpan] That is also a jump.', whole=1, hold=.2)),
        ('n', "And when I landed, everybody *bounced*.", [('impact', 1, dict(ev=.42))], dict(on=.42, hold=.3, sfx=[('boom', .42, 1.2), ('crash', .45), ('whoosh', .8)])),
        ('n', "Which *counts*.", [('counts', 1, dict(ev=.25))], dict(say='[deadpan] Which counts.', hold=.35, sfx=[('ding', .25), ('ding', .33), ('ding', .41)])),
        ('n', "By Tuesday, my mom was passing *airplanes*.", [('plane', 1, {})], dict(hud=J(17), sfx=[('whoosh', .2)])),
        ('n', "By Friday, we hit the *Moon*.", [('moonhit', 1, dict(ev=E(-.4)))], dict(hud=J(32, E(-.4)), hold=.5, sfx=[('thud', .06 + .1 * i, .35) for i in range(7)] + [('boom', E(-.4), 1.2)])),
        ('n', "So now the whole town *lives* there.", [('moonlife', 1, {})], dict(hold=.75, sfx=[('whoosh', .3, .4), ('chime', 1.4, .7), ('bark', .9, .5)])),
        ('n', "Everybody, except *Blue*.", [('alone', 1, {})], dict(pause=.1, hush=1)),
        ('n', "He's never jumped in his *life*.", [('gaze', 1, {})], dict(hush=1)),
        ('blue', "Wait for *me*!", [('first', 1, dict(ev=E(.02)))], dict(hold=.85, hud=J(1, E(.02)), sfx=[('boing', E(.02), .5), ('thud', E(.46), .4)])),
        ('blue', "Hic!", [], HIC(hold=.3, hud=J(2, .26), sfx=[('hic', 0), ('boing', .26, .7)])),       # no shot of its own: `first` goes on (sh.hic), and the cut is the opening
    ]),

    # ---- written, not staged yet (`draft`): each needs the actions it names in animkit/skills/blox/law_actions.js, a sentence each
    # below, and a caption bank. A draft is never drawn at night.

    # Three more where the record is the rule, each timed to a moment measured in the stems.
    # Talk, from its first second: there is no bass until 15.1 s, then it arrives (-70 to -30 dB). Until then the renderer thins the whole
    # mix (a high-pass at 250 Hz), so the listener has not heard bass either. The street is flat card until it lands
    'bass': dict(song='talk', cue=(15.1,), draft=dict(thin='a street of flat card, everybody thin as paper, sounds like a phone in a cup', wobble='the Mayor on a balcony, his great speech a squeak; people nodding', wind='a dancer in a club, one finger moving politely, a crowd of one-finger dancers',
                              box='a basement, Red and Blue, a dusty box the size of a fridge with a plug', plug='the plug an inch from the wall; Red shaking his head, Blue nodding', drop='on 15.1: the cone moves; the street goes from card to solid, houses fatten, hats lift, every window hums', mayor='the Mayor again, his voice now shaking tiles off the roof, delighted', granny='Grandma on a washing machine that crosses the road by itself', next='the next town over, flat, ears turning to the hill', knock='a flat hand on a solid door'), beats=[
        ('n', "In this town, nobody has ever heard *bass*.", [('thin', 1, {})], {}),
        ('n', "The mayor's speeches are *adorable*.", [('wobble', 1, {})], {}),
        ('n', "At the club, we dance with one *finger*.", [('wind', 1, {})], {}),
        ('n', "Then my brother found a *box* in the basement.", [('box', 1, {})], {}),
        ('n', "It said, do not plug *in*.", [('plug', 1, {})], dict(say='[deadpan] It said, do not plug in.')),
        ('blue', "I already plugged it *in*.", [('plug', 1, {})], dict(hold=.2)),
        ('n', "", [('drop', 1, {})], dict(mute=1, hold=2.4)),
        ('n', "The mayor got *re-elected*.", [('mayor', 1, {})], {}),
        ('n', "Grandma's washing machine left *town*.", [('granny', 1, {})], {}),
        ('n', "And the next town over sent a *complaint*.", [('next', 1, {})], {}),
        ('n', "It said... what *is* that?", [('knock', 1, {})], dict(hush=1)),
        ('blue', "Bring a *box*.", [('knock', 1, {})], dict(hold=.4)),
    ]),
    # Talk: the voice is gone from 98.6 to 102.3 s, digital silence in its stem, and comes back loud. Everybody but the piano stops
    'freeze': dict(song='talk', cue=(98.6, 102.3), draft=dict(sing='the singer on a roof, a street moving to her mouth, stopping dead when it closes', barber='a barber, scissors open, one half of a haircut', goalie='a goalkeeper in mid air, the ball past him, a seagull nest on his glove', roof='two movers on a roof with a piano on a rope, Blue below tying a shoe', breath='the singer breathing in: 98.6', slip='every person still, the rope running, the piano coming down in real time, Blue\'s eyes the only thing that moves', red='Red across the street, frozen mid step, his eyes going from the piano to the singer', hum='Red\'s mouth: closed, trembling, open', move='102.3: Blue steps left, the piano lands where he was, on the beat', bow='Red singing in the wreckage, the street moving to him, badly', stopred='Red stops to bow; everybody freezes'), beats=[
        ('n', "In this town, nobody can *move* when the singer stops.", [('sing', 1, {})], {}),
        ('n', "So never get a haircut near a *chorus*.", [('barber', 1, {})], {}),
        ('n', "Our goalie has been in the air since *March*.", [('goalie', 1, {})], {}),
        ('n', "Then two guys lifted a *piano* over my brother.", [('roof', 1, {})], {}),
        ('n', "And she took a *breath*.", [('breath', 1, {})], dict(hush=1)),
        ('n', "People stop. Pianos *don't*.", [('slip', 1, {})], dict(gap=.5, say="[deadpan] People stop. Pianos don't.")),
        ('n', "I couldn't move. But nobody said I couldn't *sing*.", [('red', .6, {}), ('hum', .4, {})], dict(gap=1.9)),
        ('n', "", [('move', 1, {})], dict(gap=3.7, until=5.4, mute=1)),
        ('n', "I'm not *good*.", [('bow', 1, {})], dict(say="[deadpan] I'm not good.")),
        ('blue', "Don't *stop*.", [('bow', 1, {})], {}),
        ('n', "So now I can never...", [('stopred', 1, {})], dict(hold=.5)),
    ]),
    # Hair of the Dog, its last half minute: the voice ends at 119.9 s, everything else at about 121. Red is the quiet after the song
    'parts': dict(song='hair-of-the-dog', cue=(119.9, 121.0), draft=dict(parts='a kitchen filling up: each person appears on the first note of their stem', mom='Mom, made of light at the edges, there while the voice sings, gone between lines', dad='Dad and the drums, blinking in on the hits', blue='Blue on the sofa, solid as long as the bass is', table='a table laid for five, four people, one empty chair with RED on it', empty='the last note: they go one by one, Mom first; the room is still; Red is in the chair', notes='Red reading notes stuck to the fridge: ATE YOUR CAKE. SORRY. MOM SAYS HI', tail='the record starts again; for its first breath all five are at the table', five='a hand up, a hand up, not quite touching', gone='the chair, empty'), beats=[
        ('n', "In this town, you only exist while your part is *playing*.", [('parts', 1, {})], {}),
        ('n', "Mom is the *singer*. She's gone between lines.", [('mom', 1, {})], {}),
        ('n', "Dad's the drums. He's *exhausting*.", [('dad', 1, {})], {}),
        ('n', "My brother's the *bass*. He never leaves the couch.", [('blue', 1, {})], {}),
        ('n', "And there's a chair for *me*.", [('table', 1, {})], {}),
        ('n', "I'm the *quiet*. After the song.", [('empty', 1, {})], dict(gap=1.2, hush=1)),
        ('n', "So I've never *met* them.", [('notes', 1, {})], dict(hush=1)),
        ('n', "They leave me *notes*.", [('notes', 1, {})], dict(hush=1)),
        ('n', "But if somebody plays it *again*...", [('tail', 1, {})], dict(hush=1)),
        ('blue', "*Hi*.", [('five', 1, {})], dict(hush=1, hold=.3)),
    ]),

    # Extras, without the music in the plot
    # the star he has to blow out last is the sun. Loop: the match that lights the dark is the first candle again
    'candles': dict(draft=dict(cake='a birthday table; every candle blown out, a star goes out in the window behind it', blaze='a cake with ninety candles, a fire engine parked beside it, Grandma flat-faced',
                               telescope='an observatory, a chair still spinning, three stars left', sneeze='Blue over a cake with nine candles, the sneeze, nine stars gone one by one', ship='a cargo ship through the cereal aisle, the captain looking at a map',
                               hush='the town round one candle, daylight behind', dark='black, then two pairs of eyes', match='a match lights: a face, one candle, the opening frame'), beats=[
        ('n', "In this town, when you blow out a candle, a *star* goes out too.", [('cake', 1, {})], {}),
        ('n', "Grandma is ninety. We just let hers *burn*.", [('blaze', 1, {})], {}),
        ('n', "The astronomer quit in *March*.", [('telescope', 1, {})], {}),
        ('n', "Then my brother Blue turned nine. And he *sneezed*.", [('sneeze', 1, dict(ev=E(-.3)))], {}),
        ('n', "Nobody could find their way *home*.", [('ship', 1, {})], {}),
        ('n', "So the next year, he only got *one*.", [('hush', 1, {})], {}),
        ('crowd', "Make a wish!", [('hush', 1, {})], dict(big=1)),
        ('n', "It was the middle of the *day*. There was only one star *out*.", [('hush', 1, dict(ev=E(-.1)))], dict(hush=1)),
        ('blue', "...Which one was *that*?", [('dark', 1, {})], dict(hush=1, hold=.5)),
        ('red', "Who's got a *match*?", [('match', 1, {})], {}),
    ]),
    # two stubborn brothers and a doubling. Loop: the last question is the first line's crime
    'pencil': dict(draft=dict(ask='a classroom, a pencil changing hands, everybody turning to look', scissors='Dad cutting the lawn with scissors', give='two pencils on a desk, then four, then eight, Red and Blue at arm\'s length', truck='lorries of pencils up the street, both brothers signing for them',
                              forest='the hills behind the town going bald', mayor='the Mayor on his knees between two walls of pencils', shake='a handshake on a mountain of pencils over the roofs', newkid='a new kid in the doorway of the classroom, patting pockets; the whole town turns'), beats=[
        ('n', "In this town, whatever you borrow, you give back *double*.", [('ask', 1, {})], {}),
        ('n', "My dad cuts the grass with *scissors*.", [('scissors', 1, {})], {}),
        ('n', "Then my brother Blue borrowed my *pencil*.", [('ask', 1, {})], {}),
        ('n', "He gave me two. But I only lent him *one*.", [('give', 1, {})], {}),
        ('n', "So now I was borrowing *his*.", [('give', 1, {})], dict(say='[deadpan] So now I was borrowing his.')),
        ('n', "I gave him four. He gave me *eight*.", [('give', 1, {})], {}),
        ('n', "By Friday, we needed *trucks*.", [('truck', 1, {})], {}),
        ('n', "By summer, we needed a *forest*.", [('forest', 1, {})], {}),
        ('n', "The mayor begged one of us to just *keep* them.", [('mayor', 1, {})], {}),
        ('n', "So we shook on it. A billion pencils. Nobody owes *anybody*.", [('shake', 1, {})], {}),
        ('n', "Then the new kid sat *down*.", [('newkid', 1, {})], dict(hush=1)),
        ('kid', "Can I borrow a *pencil*?", [('newkid', 1, {})], dict(hold=.6)),
    ]),
    # the only one awake does everybody's job for a year, and is so tired. Loop: his yawn is the one we open on
    'yawn': dict(draft=dict(yawn='a mouth opening slowly, a man asleep before he lands, a mailbox reading SEE YOU IN A YEAR', stage='a school play stopped in act one: a tree, a king, a horse, all asleep, dust', light='a car at a green light with a bird nest on it', movie='Blue on a couch, his mouth beginning',
                            clamp='the whole street diving, Red clamping his hand over Blue\'s mouth', dog='the dog, looking at us, yawning', wave='the town from above, lights going out house by house from one garden', news='a news desk on live TV, the reader folding forwards', jobs='Red delivering post, driving the bus, being the mayor, feeding forty cats', morning='every window lighting, everybody stretching', his='Red, eyes red, mouth opening'), beats=[
        ('n', "In this town, if you yawn, you sleep for a *year*.", [('yawn', 1, {})], {}),
        ('n', "The school play is still in *act one*.", [('stage', 1, {})], {}),
        ('n', "My uncle yawned at a red light. It's been green since *June*.", [('light', 1, {})], {}),
        ('n', "Then Blue stayed up *late*.", [('movie', 1, {})], {}),
        ('blue', "Aaah...", [('clamp', 1, dict(ev=.4))], dict(big=1)),
        ('n', "I got my hand there in time. But the dog *saw*.", [('dog', 1, dict(ev=E(-.2)))], {}),
        ('n', "The dog got the baker. The baker got the *bus*.", [('wave', 1, {})], {}),
        ('n', "And the news had it *live*.", [('news', 1, {})], {}),
        ('n', "So I did everybody's job. For a whole *year*.", [('jobs', 1, {})], {}),
        ('n', "Then one morning, they all woke *up*.", [('morning', 1, {})], {}),
        ('crowd', "Good morning!", [('morning', 1, {})], dict(big=1)),
        ('n', "And I was so...", [('his', 1, {})], dict(hush=1)),
        ('red', "Aaah...", [('his', 1, {})], dict(big=1)),
    ]),
    # the clap nobody wants (a dropped tray) is the one that makes him a giant. Loop: they clap for the one who fixed it
    'clap': dict(draft=dict(clapgrow='a small stage, a singer bowing and growing a head with every clap', mayor2='the Mayor\'s head through the town hall roof, still talking', small='Red, small, on the edge of the stage in an empty hall', tray='a cafeteria, a tray going down in slow motion', cafe='the cafeteria on its feet, clapping; his knees through the ceiling',
                            giant='Red over the roofs, helicopters round his hat', oceans='two oceans, one to each side of his shoes', climb='Blue climbing a hat the size of a hill to an ear', shrink='Red coming down past the windows', theirs='the town turning to Blue, hands rising; Blue shaking his head'), beats=[
        ('n', "In this town, when people clap for you, you *grow*.", [('clapgrow', 1, {})], {}),
        ('n', "The mayor gives a lot of *speeches*.", [('mayor2', 1, {})], {}),
        ('n', "Nobody has ever clapped for *me*.", [('small', 1, {})], {}),
        ('n', "Then I dropped my *tray*.", [('tray', 1, dict(ev=E(-.1)))], {}),
        ('crowd', "Ayyyy!", [('cafe', 1, {})], dict(big=1)),
        ('n', "I said please stop. They thought it was part of the *show*.", [('cafe', 1, {})], {}),
        ('n', "I could see the ocean. Then the *other* ocean.", [('oceans', 1, {})], {}),
        ('n', "Blue climbed up to my ear. It took him a *week*.", [('climb', 1, {})], {}),
        ('blue', "It wasn't even that *good*.", [('climb', 1, {})], dict(say="[deadpan] It wasn't even that good.", hush=1, hold=.4)),
        ('n', "And I came all the way *down*.", [('shrink', 1, {})], {}),
        ('n', "Everybody was so *happy* for him.", [('theirs', 1, {})], {}),
        ('blue', "No. No, no, *no*.", [('theirs', 1, {})], dict(hold=.3)),
    ]),
}


# "Four roommates, one free room" (2026-12-28): only its words, to be read once by the paid voices (the film itself: studio/dialogue/roommates.py)
STORIES['roommates'] = dict(draft=True, song='fixation', beats=[(w, t, [('build', 1, {})] if i == 0 else [], {}) for i, (w, t) in enumerate([
    ('red', "[matter of fact] Dave moved out. I get his room. Mine has no window."), ('blue', "[tired, flat] I sleep in the shower. You people keep showering."),
    ('kim', "[sleepy, flat] I sleep in the fridge. I get out when somebody wants milk."), ('green', "[polite, deadpan] I don't live here. I came to fix the wifi. In 2019."),
    ('red', "[dismissive] Pipes."), ('dave', "[exhausted, hoarse] I never moved out. You moved a couch."), ('dave', "[flat] I'm getting a sandwich."), ('dave', "[mouth full, flat] Pipes.")])])
