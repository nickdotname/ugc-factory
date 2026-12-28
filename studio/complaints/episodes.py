"""Noise complaints (@the.loose.change, beside the show): a neighbour's complaint is read out exactly as written, and then you hear the
very thing she complained about. The band's own line is the punchline, so the song is what people listen for. One narrator, the show's
clay kit (studio/show_video.py --book complaints), the same Gary as landlord, but nobody has to know the show: one complaint, one reel.

E, WAS, VOTE, DAYS, GOAL as in studio/show/episodes.py. SHOW: what the page is told besides (the tags at the top, the neighbour).
The complaints and the neighbours are fiction."""
GOAL, DAYS = 1000, 30
P = lambda act, x, z=0, yaw=0: (act, x, z, yaw)
DUO = lambda r, b: dict(red=P(r, -.47, 0, .2), blue=P(b, .47, 0, -.2))
MRS = lambda act, x=0, z=0, yaw=0: dict(mrs=P(act, x, z, yaw))
E, WAS, VOTE, SHOW = {}, {}, {}, {}

# 41: Prologue's own line ("your music is trash, buddy") is her note, word for word.
SHOW[41] = dict(neighbor=1, tag=['NOISE COMPLAINT #41', 're: @close__quarters'])
E[41] = [
    [("Noise complaint, number forty-one.", dict(cam='gary', set='coral', cast=MRS('bang'))),
     ("It's from Mrs. Alvarez, in 4B.", dict(cam='garyX', set='sea', cast=MRS('arms')))],
    [("She says the bass moved her soup.", dict(cam='prop', prop='soup:', set='sun', hold=.5)),
     ("Across the table.", dict(cam='garyX', set='plum', cast=MRS('blank'), look=dict(mrs=[1, -.6]), hold=.25))],
    [("She says one of them yells,", dict(cam='redX', set='coral', cast=dict(red=P('high', -.47, 0, .1)))),
     ("and the other one lets him.", dict(cam='two', set='coral', cast=DUO('high', 'nod'), hold=.1))],
    [("So she left the band a note.", dict(cam='gary', set='sea', cast=MRS('proud'))),
     ("Your music is trash.", dict(cam='prop', prop='note:YOUR MUSIC;IS TRASH', set='plum', hold=.45))],
    [("So they did the only reasonable thing.", dict(cam='two', set='sun', cast=DUO('look', 'nod'), hold=.15))],
    ('song', ('prologue.1',), [
        (0, dict(cam='two', set='coral', cast=DUO('sing2', 'jam'), sing=1)),
        (1.15, dict(cam='garyX', set='night', cast=MRS('hearing'), sing=1)),
        (2.2, dict(cam='garyX', set='night', cast=MRS('freeze'), sing=1))]),
    [("Complaint number forty-two.", dict(cam='prop', prop='pile:COMPLAINT 42', set='sea')),
     ("She wants a writing credit.", dict(cam='garyX', set='plum', cast=MRS('proud'), hold=.7))]]
