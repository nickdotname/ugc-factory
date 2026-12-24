"""The films of `history` (studio/history_video.py): "What if <a moment of history> ran on <our song>?"

A story is a list of beats: (shot, what the narrator says, extra). `shot` names a staged picture in studio/history/<story>.py;
None = the shot before goes on. extra: on = seconds after this beat's start that must fall on a beat of the song; drop = the
song's drop is this beat's first frame; hush = the music holds its breath; pause = silence before the line; hold = after it.
hit = the word on which the hook's music drops; stack = the question as it builds up on screen (its last state is the cover);
card = the seconds at the end that carry the song card. The question is spoken over the PAYOFF, and the last shot is that picture again.
[directions] are for ElevenLabs and never shown. `voice=False`: written, not staged yet (never drawn).

The rules (docs/brain/research/what-if-history.md): one sentence you get in two seconds; one rule; five places or more, each a
step bigger; a turn on the drop; a consequence nobody expects; a last line that is the first picture again. The jokes stand on
true details (`true`, with where they are from). Long-dead, legendary or invented people only; nobody is a caricature."""

STORIES = {
    'troy': dict(staged=True,
        song='talk', title='What if the Trojan horse was a speaker?!',
        beats=[
            ('gate', '[excited] What if the Trojan Horse was a SPEAKER?!', dict(bed='drop', hit='SPEAKER', stack=['WHAT IF THE', 'TROJAN HORSE', 'WAS A SPEAKER?!'], hold=.45)),
            ('knock', 'Ten years, the Greeks knock. Nobody opens.', dict(bed='knock')),
            ('belly', 'So they build a horse. Thirty guys. ONE bassline.', dict(bed='wood')),
            ('wall', "Troy LOVES it! Won't fit the gate? They knock down their own WALL!", dict(bed='near')),
            ('cassandra', "[shouting] Cassandra yells: it's a trap! Nobody can HEAR her.", dict(bed='loud')),
            ('midnight', '[whispers] Midnight. The belly opens...', dict(bed='hush', cap=430, pause=.1, hold=.9)),
            ('jump', '[excited] Thirty Greeks jump out to FIGHT!', dict(bed='drop', drop=1, pause=.25)),
            ('song', 'And Troy yells: ONE MORE SONG!', dict(bed='drop')),
            ('party', "War's over. And Helen? She's with the BAND.", dict(bed='drop')),
            ('morning', '[calm] Next morning... knock, knock.', dict(bed='far', hold=.3)),
            ('again', '[excited] A BIGGER horse!', dict(bed='drop', card=2.7, hold=2.75)),
        ],
        true=['The Trojans broke their own walls to bring the horse in, and it stuck at the gate: Virgil, Aeneid 2.234-243',
              'Cassandra warned them and was not believed: Aeneid 2.246-247', 'The war lasted ten years; thirty men in the horse is one of several ancient counts']),
    'pyramid': dict(staged=True,
        song='talk', title='What if the pyramids were built on the beat?!',
        beats=[
            ('hook', '[excited] What if the pyramids were built on the BEAT?!', dict(bed='drop', hit='BEAT', stack=['WHAT IF THE', 'PYRAMIDS WERE', 'BUILT ON THE BEAT?!'], hold=.45)),
            ('stuck', 'One block, two and a half tons. Nobody can move it.', dict(bed='quiet')),
            ('drummer', 'Then the drummer shows up... and it SLIDES!', dict(bed='drop', before='quiet', dropword='SLIDES', hold=1.5)),
            ('wet', 'One kick, one block! They wet the sand. They hit it HARDER!', dict(bed='drop')),
            ('names', "This crew's called the DRUNKARDS. That's REAL!", dict(bed='drop')),
            ('rise', 'Two million blocks! Twenty-odd years! ONE song!', dict(bed='drop')),
            ('stop', '[deadpan] Then the song stops. One block early.', dict(bed='stop', pause=.3)),
            ('today', 'Go look. The top is STILL missing.', dict(bed='quiet', cap=430)),
            ('again', '[excited] So... from the TOP!', dict(bed='drop', hit='TOP', card=2.7, hold=2.75)),
        ],
        true=["The gang called the Drunkards of Menkaure left its name on the third pyramid's stones: Discover Magazine on the workers' graffiti",
              'About 2.3 million blocks, near 2.5 tons on average, 20 (Herodotus) to 27 years; the capstone was already gone in antiquity: Wikipedia, Great Pyramid of Giza',
              'Wet sand halves the pull on a sledge: JSTOR Daily on the 2014 Amsterdam study']),
    # ---- written, not staged yet (never drawn): `pics` says what each shot needs; every `hook` is the payoff, every `again` the same picture ----
    'stonehenge': dict(
        song='talk', title='What if Stonehenge was a drum kit?!',
        beats=[
            ('hook', '[excited] What if Stonehenge was a DRUM KIT?!', dict(bed='drop', hit='DRUM', stack=['WHAT IF', 'STONEHENGE', 'WAS A DRUM KIT?!'], hold=.45)),
            ('drag', 'They drag the stones a hundred and fifty miles. Nobody asks why.', dict(bed='knock')),
            ('tap', 'One guy taps one. It RINGS! That part is real.', dict(bed='wood')),
            ('ring', 'So they stand them in a circle. Snare. Tom. Tom. BIGGER tom.', dict(bed='near')),
            ('sheep', 'Fifteen hundred years of sound check. The sheep are DONE.', dict(bed='loud')),
            ('sunrise', '[whispers] Midsummer. Sunrise. One guy lifts the stick...', dict(bed='hush', pause=.1, hold=.9)),
            ('hit', '[excited] The whole hill JUMPS!', dict(bed='drop', drop=1, pause=.25)),
            ('lintel', 'He hits it so hard the top ones never come OFF.', dict(bed='drop')),
            ('today', '[deadpan] Five thousand years later. Nobody knows what it was for.', dict(bed='far')),
            ('again', '[excited] The SHEEP know!', dict(bed='drop', hit='SHEEP', card=2.7, hold=2.75)),
        ],
        pics='the payoff: a drummer in fur in the middle of the ring at sunrise, a stone a drum, the hill full of dancers and sheep; a rope team in rain; one stone struck, rings in the air; the ring going up a stone a beat; sheep with folded ears; the sun exactly between two stones; the hill jumping; today: a fence, two visitors, one sheep nodding',
        true=['Some of the bluestones came from Wales, about 150 miles away, and some ring when struck (check the source before staging)', 'The circle was built and rebuilt over roughly 1,500 years, begun about 3000 BC (check)']),
    'moon': dict(
        song='suspended', title='What if the first thing on the moon was a rave?!',
        beats=[
            ('hook', '[excited] What if the first moon landing was a RAVE?!', dict(bed='drop', hit='RAVE', stack=['WHAT IF THE', 'FIRST MOON LANDING', 'WAS A RAVE?!'], hold=.45)),
            ('step', 'One small step. Two small steps. Clap. Clap.', dict(bed='near')),
            ('silent', 'They turn it all the way UP. Nothing. There is no air.', dict(bed='stop')),
            ('boots', 'So they put their boots on the speaker. And they FEEL it.', dict(bed='wood')),
            ('jump', 'One jump takes four seconds. That is ONE bar.', dict(bed='near')),
            ('earth', '[whispers] Down on Earth, everybody leans in to the TV...', dict(bed='hush', pause=.1, hold=.9)),
            ('plug', '[excited] Somebody plugs in the RADIO!', dict(bed='drop', drop=1, pause=.25)),
            ('world', 'The whole planet is jumping! In SLOW motion!', dict(bed='drop')),
            ('leave', 'They fly home. They leave the footprints. All of them on the BEAT.', dict(bed='far')),
            ('again', '[excited] Same time next MONTH!', dict(bed='drop', hit='MONTH', card=2.7, hold=2.75)),
        ],
        pics='an invented crew (no real mission, flag or name): the lander as a stage, dust fans off every kick; the volume knob in a big glove and total silence; boots on a cone; a jump that hangs for a bar; living rooms of toy people round one small screen; the cable going in; Earth rising in time; a square dance of footprints',
        true=['No air, so no sound on the moon; what you touch still shakes you', 'A jump under a sixth of the gravity lasts several times as long', 'The footprints stay for a very long time: no wind, no rain (check wording before staging)']),
    'pisa': dict(
        song='hair-of-the-dog', title='What if the Tower of Pisa is leaning because of the bass?!',
        beats=[
            ('hook', '[excited] What if the Tower of Pisa leans because of the BASS?!', dict(bed='drop', hit='BASS', stack=['WHAT IF THE', 'TOWER OF PISA', 'LEANS FROM BASS?!'], hold=.45)),
            ('floor1', 'They build floor one. They have a party. Straight.', dict(bed='knock')),
            ('floor2', 'Floor two! Bigger party! Still straight!', dict(bed='wood')),
            ('floor3', 'Floor three. Somebody moves the bass to ONE side.', dict(bed='near')),
            ('stop', '[deadpan] They stop for a hundred years. To think about it.', dict(bed='stop')),
            ('crooked', 'Then they build the rest crooked. The OTHER way. That is real!', dict(bed='loud')),
            ('bells', '[whispers] Two hundred years. Seven bells. One for every note...', dict(bed='hush', pause=.1, hold=.9)),
            ('ring', '[excited] They ring ALL of them!', dict(bed='drop', drop=1, pause=.25)),
            ('photo', 'And the whole town runs over to hold it UP!', dict(bed='drop')),
            ('today', '[deadpan] They are still doing it. For the photo.', dict(bed='far')),
            ('again', '[excited] Okay, move the BASS back!', dict(bed='drop', hit='BASS', card=2.7, hold=2.75)),
        ],
        pics='the tower nodding over a full square at night; one, two, three floors with a party on each, a jar rolling faster every time; an empty site with a cat and a hundred years of weather; bent floors; seven bells; the crowd with their hands up, holding it; visitors today in the same pose',
        true=['Built over almost two hundred years with a break of about a century after it began to lean at the third floor; the upper floors were built curved against the lean; seven bells, one a note (check the numbers before staging)']),
    'goats': dict(
        song='notta-problem', title='What if goats discovered coffee and the drop?!',
        beats=[
            ('hook', '[excited] What if goats found coffee... and the DROP?!', dict(bed='drop', hit='DROP', stack=['WHAT IF GOATS', 'FOUND COFFEE', 'AND THE DROP?!'], hold=.45)),
            ('herd', 'A herder in Ethiopia. Forty goats. Very calm goats.', dict(bed='knock')),
            ('berry', 'One goat eats a red berry.', dict(bed='wood')),
            ('ear', 'Its ear moves. Then its foot. Then ALL its feet.', dict(bed='near')),
            ('pass', 'It tells the others. Goats tell EVERYBODY.', dict(bed='loud')),
            ('night', '[whispers] That night the hill is quiet. Too quiet...', dict(bed='hush', pause=.1, hold=.9)),
            ('dance', '[excited] FORTY goats! TWO legs! ONE song!', dict(bed='drop', drop=1, pause=.25)),
            ('herder', 'The herder tries a berry. Now he can HEAR it.', dict(bed='drop')),
            ('world', '[deadpan] A thousand years later you need two cups to answer an email.', dict(bed='far')),
            ('again', '[excited] The goats need ONE!', dict(bed='drop', hit='ONE', card=2.7, hold=2.75)),
        ],
        pics='a green hill at night, forty goats on two legs in a ring, the herder in the middle in good cloth, drawn with care; one goat, one bush, one red berry; the ear, the foot; berries passed along a line; eyes in the dark; the drop; a kitchen today with a goat looking in at the window',
        true=['The legend of Kaldi and his dancing goats: a legend, first written down in the 1600s, and told here as one (check the date before staging)']),
    'giraffe': dict(
        song='talk', title='What if they shipped a giraffe to China for the high notes?!',
        beats=[
            ('hook', '[excited] What if they shipped a giraffe to China for the HIGH notes?!', dict(bed='drop', hit='HIGH', stack=['WHAT IF THEY', 'SHIPPED A GIRAFFE', 'FOR THE HIGH NOTES?!'], hold=.45)),
            ('choir', 'The palace has a choir. Lows, great. Mids, great. Highs... no.', dict(bed='knock')),
            ('ship', 'So the biggest ships in the world go looking.', dict(bed='wood')),
            ('find', 'They come back with a GIRAFFE. That part is real!', dict(bed='near')),
            ('door', 'It does not fit the door. It does not fit the ROOM.', dict(bed='loud')),
            ('hush', '[whispers] The whole court leans in. It opens its mouth...', dict(bed='hush', pause=.1, hold=.9)),
            ('hum', '[excited] It HUMS! The lowest note anybody ever HEARD!', dict(bed='drop', drop=1, pause=.25)),
            ('party', 'Hats! Roofs! The entire palace is BASS now!', dict(bed='drop')),
            ('order', '[deadpan] They order another one.', dict(bed='far')),
            ('again', '[excited] A TALLER one!', dict(bed='drop', hit='TALLER', card=2.7, hold=2.75)),
        ],
        pics='the giraffe through the palace roof like a mic stand, the court dancing under it (invented courtiers in real silk, dignified and having the time of their lives; the emperor never shown); a choir with a gap; a treasure ship with a neck over the rail; a door taken off, then a roof; the hum shaking every tile; the second giraffe, taller',
        true=['A giraffe reached the Ming court in 1414, sent from Bengal, and the painting of it survives (Smithsonian, Science News)', 'Giraffes hum, low and mostly at night (check the source before staging)']),
    'vinyl': dict(
        song='wont-be-the-same-again', title='What if the Vikings only raided for vinyl?!',
        beats=[
            ('hook', '[excited] What if the Vikings only raided for VINYL?!', dict(bed='drop', hit='VINYL', stack=['WHAT IF VIKINGS', 'ONLY RAIDED', 'FOR VINYL?!'], hold=.45)),
            ('gold', 'They hit the beach. Past the gold. Past the sheep.', dict(bed='knock')),
            ('comb', 'Real Vikings combed their hair every day. These ones clean the needle TOO.', dict(bed='wood')),
            ('west', 'Iceland! Greenland! CANADA! For ONE rare single.', dict(bed='near')),
            ('shelf', 'They sort them by colour. There is a FIGHT about it.', dict(bed='loud')),
            ('home', '[whispers] Home. A thousand records. The village goes quiet...', dict(bed='hush', pause=.1, hold=.9)),
            ('player', '[deadpan] Nobody owns a record player.', dict(bed='drop', drop=1, pause=.25)),
            ('spin', 'So they spin the SHIP!', dict(bed='drop')),
            ('again', '[excited] One more TRIP!', dict(bed='drop', hit='TRIP', card=2.7, hold=2.75)),
        ],
        pics='the payoff: a longship turning on the ice like a record, an axe for a needle, the village dancing; a beach with gold, sheep and a record stall; combs; three coasts on three beats; a longhouse of shelves; a thousand faces',
        true=['Combs are among the commonest Viking finds; Norse people were in Newfoundland in 1021']),
    'wall': dict(
        song='fixation', title='What if the Great Wall was an equaliser?!',
        beats=[
            ('hook', '[excited] What if the Great Wall was an EQUALISER?!', dict(bed='drop', hit='EQUALISER', stack=['WHAT IF THE', 'GREAT WALL WAS', 'AN EQUALISER?!'], hold=.45)),
            ('fader', 'Every tower is a fader. Push one up, the desert gets BASS.', dict(bed='wood')),
            ('rice', 'They stick it together with rice. That is REAL!', dict(bed='near')),
            ('smoke', 'The guards used to signal with smoke. Now they signal with SNARE.', dict(bed='loud')),
            ('all', '[whispers] One night, somebody pushes them all up...', dict(bed='hush', pause=.1, hold=.9)),
            ('riders', '[excited] The army they built it to keep OUT? Front row!', dict(bed='drop', drop=1, pause=.25)),
            ('cook', 'The cooks send out the rest of the RICE.', dict(bed='drop')),
            ('moon', '[deadpan] You cannot see it from the moon. You can feel it.', dict(bed='far')),
            ('again', '[excited] Turn it UP!', dict(bed='drop', hit='UP', card=2.7, hold=2.75)),
        ],
        pics='the payoff: the wall over green hills at night, towers sliding to the real bands of the song, people dancing on both sides of it; masons with rice pots; smoke and snare; riders in their own good coats, guests and not a joke',
        true=['Ming builders used sticky rice in the mortar; the towers signalled with smoke; the wall cannot be seen from the moon by eye']),
    'snare': dict(
        song='myth-of-sisyphus', title='What if we found the snare before fire?!',
        beats=[
            ('hook', '[excited] What if we found the SNARE before FIRE?!', dict(bed='drop', hit='FIRE', stack=['WHAT IF WE', 'FOUND THE SNARE', 'BEFORE FIRE?!'], hold=.45)),
            ('rock', 'It is cold. It is dark. Somebody hits a rock.', dict(bed='stop')),
            ('two', 'They hit it again. On TWO. And FOUR.', dict(bed='wood')),
            ('paint', 'Grandma paints it on the wall.', dict(bed='near')),
            ('flute', 'Somebody brings a flute. Forty thousand years old. That is REAL!', dict(bed='loud')),
            ('mammoth', '[whispers] Then the mammoth comes...', dict(bed='hush', pause=.1, hold=.9)),
            ('nod', '[excited] It is NODDING!', dict(bed='drop', drop=1, pause=.25)),
            ('spark', 'They hit it so hard they get a SPARK! Fire!', dict(bed='drop')),
            ('drummer', '[deadpan] Everybody looks at the fire. Nobody looks at the drummer.', dict(bed='far')),
            ('again', '[excited] So the drummer goes AGAIN!', dict(bed='drop', hit='AGAIN', card=2.7, hold=2.75)),
        ],
        pics='the payoff: a cave full of dancers round a fire, the drawings dancing on the wall, a mammoth of rope and wool in the doorway; before it only sparks on two and four, hands and eyes first; ochre drawings that move; the drummer alone at the edge of the light',
        true=['Bone and ivory flutes from caves in southern Germany are about 40,000 years old']),
    'apple': dict(
        song='prologue', title="What if Newton's apple was the drop?!",
        beats=[
            ('hook', "[excited] What if Newton's apple was the DROP?!", dict(bed='drop', hit='DROP', stack=['WHAT IF', "NEWTON'S APPLE", 'WAS THE DROP?!'], hold=.45)),
            ('wait', 'Sixteen sixty-six. He sits under a tree and waits.', dict(bed='knock')),
            ('build', 'It builds. The apple shakes. Not yet.', dict(bed='wood')),
            ('village', 'It builds for a YEAR. The village waits. The COWS wait.', dict(bed='near')),
            ('quiet', '[whispers] Then the birds stop...', dict(bed='hush', pause=.1, hold=.9)),
            ('fall', '[excited] EVERYTHING drops! Hats! Wigs! The BELL!', dict(bed='drop', drop=1, pause=.25)),
            ('law', 'He writes it down: the drop is the same for EVERYBODY.', dict(bed='drop')),
            ('today', '[deadpan] That tree is still alive. Go look.', dict(bed='far')),
            ('again', '[excited] The apple is SHAKING!', dict(bed='drop', hit='SHAKING', card=2.7, hold=2.75)),
        ],
        pics='the payoff: an orchard at dusk, hats, wigs, a church bell and one apple in the air over a dancing village; the seasons going round one man on a bench; cows on benches; the drop, all of it landing on one frame; the tree today behind its little fence',
        true=['Newton was home from Cambridge while the plague had closed it; the old tree at Woolsthorpe still grows; without air everything falls alike']),
}


def ready(): return sorted(k for k, v in STORIES.items() if v.get('staged'))
