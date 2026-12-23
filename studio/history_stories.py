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
    # ---- written, not staged yet (never drawn): `pics` says what each shot needs --------------------------------------------
    'vinyl': dict(
        song='wont-be-the-same-again', title='What if the Vikings only raided for vinyl?!',
        beats=[
            ('beach', '[excited] What if the Vikings only raided for VINYL?!', dict(bed='drop')),
            ('gold', "A longship hits the beach. They walk past the gold. Past the sheep. They want the RECORDS.", dict(bed='knock')),
            ('comb', 'Real Vikings combed their hair every day. These ones do the B-sides too.', dict(bed='wood')),
            ('west', 'Iceland! Greenland! CANADA! Five hundred years before Columbus, for ONE rare single.', dict(bed='near')),
            ('shelf', "They sort them by colour. There's a fight about it.", dict(bed='loud')),
            ('home', '[whispers] They get home. A thousand records. The whole village goes quiet...', dict(bed='hush', hold=.8)),
            ('player', '[deadpan] Nobody owns a record PLAYER.', dict(bed='drop', drop=1)),
            ('again', '[excited] Okay! One more TRIP!', dict(bed='far', hold=.3)),
        ],
        pics='a longship with a crate for a hold; a beach with gold, sheep, a record stall; combs; three coasts wiped past on the beat; a longhouse of shelves; the village holding a record up like a mirror; the ship leaving = the ship landing, reversed',
        true=['Combs are among the commonest Viking finds; Norse people reached Newfoundland about the year 1000 (dated to 1021)']),
    'wall': dict(
        song='fixation', title='What if the Great Wall was an equaliser?!',
        beats=[
            ('towers', '[excited] What if the Great Wall was an EQUALISER?!', dict(bed='drop')),
            ('fader', 'Every tower is a fader. Push one up, and the desert gets BASS.', dict(bed='wood')),
            ('rice', "They stick it together with rice. That's REAL!", dict(bed='near')),
            ('smoke', 'The guards used to signal with smoke. Now they signal with SNARE.', dict(bed='loud')),
            ('all', '[whispers] One night, somebody pushes them all up...', dict(bed='hush', hold=.8)),
            ('riders', '[excited] The army they built it to keep OUT? Front row.', dict(bed='drop', drop=1)),
            ('moon', "[deadpan] You can't see it from the moon. But somebody up there is nodding.", dict(bed='far')),
            ('back', 'Turn it UP!', dict(bed='far', hold=.3)),
        ],
        pics='the wall over green hills, towers sliding up and down like faders to the real bands of the song; masons with rice pots; smoke against snare; riders on horses who dance on both sides (invented people, their own coats, nobody a joke); an invented astronaut; the wall again from the first camera',
        true=['Ming builders put sticky rice in the mortar; the towers signalled with smoke and fire; the wall cannot be seen from the moon by eye']),
    'snare': dict(
        song='myth-of-sisyphus', title='What if we found the snare before fire?!',
        beats=[
            ('dark', '[excited] What if we found the SNARE before FIRE?!', dict(bed='quiet')),
            ('rock', "It's cold. It's dark. Somebody hits a rock.", dict(bed='stop')),
            ('two', 'They hit it again. On TWO... and FOUR.', dict(bed='wood')),
            ('paint', 'Grandma paints it on the wall. The oldest flute we have is forty thousand years old. Somebody was already in a BAND.', dict(bed='near')),
            ('mammoth', '[whispers] Then the mammoth comes...', dict(bed='hush', hold=.8)),
            ('nod', "[excited] It's NODDING!", dict(bed='drop', drop=1)),
            ('spark', 'They hit the rocks so hard they get a spark. FIRE!', dict(bed='drop')),
            ('drummer', '[deadpan] Everybody looks at the fire. Nobody looks at the drummer.', dict(bed='drop')),
            ('out', "So the drummer stops. And the fire goes out.", dict(bed='stop', hold=.5)),
        ],
        pics='a cave lit by the moon, then only by sparks on two and four; hands and eyes first; ochre drawings that move; a mammoth of rope and wool filling the cave mouth; the fire; the drummer alone at the edge of the light; dark again = the first frame',
        true=['Bone and ivory flutes from caves in southern Germany are about 40,000 years old']),
    'apple': dict(
        song='prologue', title="What if Newton's apple was the drop?!",
        beats=[
            ('tree', "[excited] What if Newton's apple was the DROP?!", dict(bed='drop')),
            ('wait', 'Sixteen sixty-six. He sits under a tree and waits for the drop.', dict(bed='quiet')),
            ('build', 'It builds. The apple shakes. Not yet.', dict(bed='wood')),
            ('village', 'It builds for a YEAR. The village waits. The COWS wait.', dict(bed='near')),
            ('quiet', '[whispers] Then the birds stop...', dict(bed='hush', hold=.8)),
            ('fall', '[excited] EVERYTHING drops! Hats! Wigs! The bell! All at the same SPEED!', dict(bed='drop', drop=1)),
            ('law', 'And he writes it down: the drop is the same for EVERYBODY.', dict(bed='drop')),
            ('today', "[deadpan] That tree is still alive. Go look.", dict(bed='far')),
            ('again', '[whispers] The apple is shaking.', dict(bed='far', hold=.4)),
        ],
        pics='an orchard with one tree and one apple; the seasons going round him; a village on benches; the drop: hats, wigs, a church bell, a cow and the apple landing on the same frame; the tree today behind its little fence; the apple',
        true=['Newton was home from Cambridge in 1665-66 while the plague had closed it; the old tree at Woolsthorpe still grows; in a vacuum everything falls alike']),
}


def ready(): return sorted(k for k, v in STORIES.items() if v.get('staged'))
