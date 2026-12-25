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
    'phonograph': dict(film='phonograph', song='prologue', title='How do you record a song without electricity?', voice='bm_fable', speed=1.04,
        phrase=69.66, drop=69.281, open=16,      # phrase: where the sung line begins; drop: the downbeat; open: beats after it when the record itself takes over
        shots=[
            ('plug', dict(fx=[(.35, 'wood', .8), (1.25, 'wood', .7), (2.05, 'wood', .6)]), ('say', 'How do you record a song without electricity?'), ('hold', .2)),
            ('sheet', {}, ('say', 'Start with a sheet of paper. Sing at it.'), ('song', 'paper', 0, 2.95), ('say', 'It trembles.'), ('hold', .15)),
            ('glue', {}, ('say', 'Glue a needle underneath. Now the needle trembles too.'), ('hold', .1)),
            ('hole', {}, ('song', 'scratch', 0, 1.25), ('say', 'But it only digs one hole.'), ('hold', .2)),
            ('slide', {}, ('say', 'So slide some soft wax under it, and sing.'), ('song', 'scratch', 0, 2.95)),
            ('hills', dict(card='YOUR VOICE'), ('say', "See those hills? That's your voice."), ('hold', .9)),
            ('out', dict(fx=[(.55, 'tick', .7)]), ('say', "Three seconds later, you're out of wax."), ('hold', .25)),
            ('wrap', dict(fx=[(1.5, 'wood', .6)]), ('say', 'So wrap the wax around a cylinder.'), ('hold', .15)),
            ('over', {}, ('say', "One turn, and you're singing over yourself."), ('song', 'mess', 0, 1.6)),
            ('screw', {}, ('say', 'Put it on a screw. Every turn moves it one thread along.'), ('hold', .2)),
            ('spiral', {}, ('song', 'clean', 0, 2.95)),
            ('blunt', dict(fx=[(1.0, 'tick', .5)]), ('say', 'Now swap in a blunt needle, go back to the start, and turn.'), ('hold', .1)),
            ('ride', {}, ('say', 'This time the hills push the needle, and the needle pushes the paper.'), ('hold', .3)),
            ('sings', {}, ('song', 'whisper', 0, 2.95), ('say', 'It sings back. Very, very quietly.'), ('hold', .15)),
            ('horn', dict(fx=[(1.0, 'clank', .5)]), ('say', 'Add a horn. Same paper, better grip on the air.'), ('song', 'horn', 0, 2.95)),
            ('wobble', {}, ('song', 'wobble', 0, 1.9), ('say', "But your hand isn't steady, so neither is the song.")),
            ('weight', dict(fx=[(.5, 'clank', .5)]), ('say', 'Let a falling weight turn it. It never gets tired.'), ('hold', .1)),
            ('faster', {}, ('song', 'faster', 0, 5.0), ('say', 'It does get faster.'), ('hold', .15)),
            ('balls', {}, ('say', 'So add two spinning balls. Too fast, they swing out and pull a brake.'), ('song', 'brake', 0, 2.4)),
            ('shave', dict(fx=[(.1, 'shave', .8)]), ('say', 'Shave the wax clean. Get the whole band around the horn.'), ('hold', .15)),
            ('go', dict(fx=[(.2, 'clank', .5)]), ('say', 'And let go.'), ('hold', .3)),
            ('play1', dict(drop=True), ('beats', 4)),
            ('play2', {}, ('beats', 2)),
            ('play3', {}, ('beats', 2)),
            ('soot', dict(card='1860'), ('beats', 8), ('say', 'In 1860, somebody ran a machine that could only draw the line.')),
            ('light', dict(card='2008'), ('beats', 6), ('say', 'Nobody could play it, until 2008. It was a song.')),
            ('last', {}, ('beats', 10))]),
}
