"""The films of `history` (studio/history_video.py): "What if <a moment of history> ran on <our song>?"

A story is a list of beats: (shot, what the narrator says, extra). `shot` names a staged picture in studio/history/<story>.py;
None = the shot before goes on. extra: on = seconds after this beat's start that must fall on a beat of the song; drop = the
song's drop is this beat's first frame; hush = the music holds its breath; pause = silence before the line; hold = after it.
[directions] are for ElevenLabs and never shown. `voice=False`: written, not staged yet (never drawn).

The rules (docs/brain/research/what-if-history.md): one sentence you get in two seconds; one rule; five places or more, each a
step bigger; a turn on the drop; a consequence nobody expects; a last line that is the first picture again. The jokes stand on
true details (`true`, with where they are from). Long-dead, legendary or invented people only; nobody is a caricature."""

STORIES = {
    'troy': dict(staged=True,
        song='talk', title='What if the Trojan horse was a speaker?!',
        beats=[
            ('gate', '[excited] What if the Trojan Horse was a SPEAKER?!', dict(bed='drop', hold=.15)),
            ('knock', 'Ten years, the Greeks knock. Nobody opens.', dict(bed='knock')),
            ('belly', 'So they build a horse. Thirty guys. ONE bassline.', dict(bed='wood')),
            ('wall', "Troy LOVES it! Won't fit the gate? They knock down their own WALL!", dict(bed='near')),
            ('cassandra', "[shouting] Cassandra yells: it's a trap! Nobody can HEAR her.", dict(bed='loud')),
            ('midnight', '[whispers] Midnight. The belly opens...', dict(bed='hush', cap=430, pause=.1, hold=.9)),
            ('jump', '[excited] Thirty Greeks jump out to FIGHT!', dict(bed='drop', drop=1, pause=.25)),
            ('song', 'And Troy yells: ONE MORE SONG!', dict(bed='drop')),
            ('party', "War's over. And Helen? She's with the BAND.", dict(bed='drop')),
            ('morning', '[calm] Next morning... knock, knock. A BIGGER horse.', dict(bed='far', hold=.35)),
        ],
        true=['The Trojans broke their own walls to bring the horse in, and it stuck at the gate: Virgil, Aeneid 2.234-243',
              'Cassandra warned them and was not believed: Aeneid 2.246-247', 'The war lasted ten years; thirty men in the horse is one of several ancient counts']),
    'pyramid': dict(staged=True,
        song='talk', title='What if the pyramids were built on the beat?!',
        beats=[
            ('hook', '[excited] What if the pyramids were built on the BEAT?!', dict(bed='drop', hold=.1)),
            ('stuck', 'One block, two and a half tons. Nobody can move it.', dict(bed='quiet')),
            ('drummer', 'Then the drummer shows up... and it SLIDES!', dict(bed='drop', before='quiet', dropword='SLIDES', hold=1.5)),
            ('wet', 'One kick, one block! They wet the sand. They turn it UP!', dict(bed='drop')),
            ('names', "This crew's called the DRUNKARDS. That's REAL!", dict(bed='drop')),
            ('rise', 'Two million blocks! Twenty-odd years! ONE song!', dict(bed='drop')),
            ('stop', '[deadpan] Then the song stops. One block early.', dict(bed='stop', pause=.3)),
            ('today', 'Go look. The top is STILL missing.', dict(bed='quiet', cap=430)),
            ('again', '[excited] So... from the TOP!', dict(bed='quiet', hold=.3)),
        ],
        true=["The gang called the Drunkards of Menkaure left its name on the third pyramid's stones: Discover Magazine on the workers' graffiti",
              'About 2.3 million blocks, near 2.5 tons on average, 20 (Herodotus) to 27 years; the capstone was already gone in antiquity: Wikipedia, Great Pyramid of Giza',
              'Wet sand halves the pull on a sledge: JSTOR Daily on the 2014 Amsterdam study']),
}


def ready(): return sorted(k for k, v in STORIES.items() if v.get('staged'))
