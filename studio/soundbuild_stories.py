"""The films of `soundbuild` (studio/soundbuild_video.py, @sonic.dancer): "how do you make this sound without ...?", and you build the thing.

A film is a list of shots (name in studio/soundbuild/<film>.py, what happens in it). What happens is a row of
  ('say', words)          the narrator
  ('song', stage, a, b)   seconds a-b after `phrase` of the song as that stage of the machine sounds (STAGES in soundbuild_video.py)
  ('hold', seconds)       nothing is said
  ('beats', n)            only after the drop: the song runs on, the shot is n beats long, whatever is said in it is said over the song
and optionally `card`: one or two words on screen, `fx`: (seconds into the shot, sound, gain).
Rules (docs/brain/styles.md, soundbuild): the problem is there in the first second; the viewer is the builder ("you"); the obvious idea is
seen failing before anybody says so; every fix makes the next problem; the voice is told what the picture cannot show; the song is the pay-off
and every stage is made of its own stems; every claim has a source in the note; nobody's name, no brand, no asks."""

STORIES = {
    'phonograph': dict(film='phonograph', song='prologue', title='How do you record a song without electricity?', voice='bm_fable', speed=1.2,
        phrase=69.66, drop=69.281, open=24,      # phrase: where the sung line begins; drop: the downbeat; open: beats after it when the record itself takes over
        shots=[
            ('plug', dict(fx=[(.35, 'wood', .8), (1.25, 'wood', .7), (2.05, 'wood', .6)]), ('say', 'How do you record a song without electricity?'), ('hold', .1)),
            ('sheet', {}, ('say', 'Take a sheet of paper. Sing at it.'), ('song', 'paper', 0, 2.95), ('say', 'It trembles.')),
            ('glue', dict(fx=[(.8, 'tick', .5)]), ('say', 'Glue on a needle.'), ('hold', .25)),
            ('hole', {}, ('song', 'scratch', 0, 1.0), ('say', 'Now it digs a hole. One hole.'), ('hold', .1)),
            ('slide', {}, ('say', 'So slide soft wax under it, and sing.'), ('song', 'scratch', 0, 2.95)),
            ('hills', dict(card='YOUR VOICE'), ('say', "See those hills? That's your voice."), ('hold', .7)),
            ('out', dict(fx=[(.55, 'tick', .7)]), ('say', "Three seconds, and you're out of wax."), ('hold', .1)),
            ('wrap', dict(fx=[(1.4, 'wood', .6)]), ('say', 'So wrap it around a cylinder.'), ('hold', .15)),
            ('over', {}, ('say', "One turn, and you're singing over yourself."), ('song', 'mess', 0, 1.1)),
            ('screw', {}, ('say', 'Put it on a screw. Every turn moves it along.'), ('hold', .05)),
            ('spiral', {}, ('song', 'clean', 0, 1.9)),
            ('blunt', dict(fx=[(.8, 'tick', .5)]), ('say', 'Now a blunt needle, back to the start, and turn.'), ('hold', .1)),
            ('ride', {}, ('say', 'The hills push the needle. The needle pushes the paper.'), ('hold', .1)),
            ('sings', {}, ('song', 'whisper', 0, 2.95), ('say', 'It sings back. Very, very quietly.')),
            ('horn', dict(fx=[(.8, 'clank', .5)]), ('say', 'Add a horn. Same paper, better grip on the air.'), ('song', 'horn', 0, 2.95)),
            ('wobble', {}, ('song', 'wobble', 0, 1.6), ('say', 'But your hand wobbles, so the song does too.')),
            ('weight', dict(fx=[(.5, 'clank', .5)]), ('say', 'Let a falling weight turn it. It never gets tired.'), ('hold', .05)),
            ('faster', {}, ('song', 'faster', 0, 3.6), ('say', 'It does get faster.')),
            ('balls', {}, ('say', 'Add two spinning balls. Too fast, they swing out and pull a brake.'), ('song', 'brake', 0, 1.9)),
            ('shave', dict(fx=[(.1, 'shave', .8)]), ('say', 'Shave the wax clean.'), ('hold', .15)),
            ('band', {}, ('say', 'Get the whole band around the horn.'), ('hold', .05)),
            ('go', dict(fx=[(.75, 'clank', .5)]), ('say', 'And let go.'), ('hold', .25)),
            ('play1', dict(drop=True), ('beats', 4)),
            ('play2', {}, ('beats', 2)),
            ('play3', {}, ('beats', 2)),
            ('soot', dict(card='1860'), ('beats', 8), ('say', 'In 1860, somebody ran a machine that could only draw the line.')),
            ('light', dict(card='2008'), ('beats', 8), ('say', 'Nobody could play it, until 2008. It was a song.')),
            ('last', {}, ('beats', 8))]),
}
