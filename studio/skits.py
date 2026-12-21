"""Cartoon band skits for the Loose Change (style `skit`, 2026-12-21): a problem said on frame 0, a cut to a reaction by
about two seconds, a caption colour per person, and the joke lands on the song: the sung line is the answer.

    SKITS[moment id in studio/punchlines.json] = [{'who': who sings the line, 'before': [...], 'after': [...]}, ...]
    a beat = (who is on screen: red | blue | two, the caption, whose caption, what the red hat does, what the blue hat does)

`before` runs up to the line's first attack, `after` from its last word. *stars* are stage directions. These are two
cartoon hats, so they may do anything; nothing here claims a fact about the band (no names, places, dates, numbers of
rehearsals). No asks, no song or band name in a caption. What a body can do is ACTS in skit.html."""
ACTS = ('play', 'hopeful', 'blank', 'breathe', 'look', 'shrug', 'arms', 'sing', 'point', 'nod', 'freeze')
SKITS = {
    'prologue.1': [dict(who='blue', before=[('red', 'ok. be honest', 'red', 'hopeful', 'blank'),
                                            ('blue', '*blinks*', 'blue', 'hopeful', 'blank'),
                                            ('red', "it's not finished", 'red', 'shrug', 'blank'),
                                            ('blue', '*breathes in*', 'blue', 'hopeful', 'breathe')],
                        after=[('red', 'so you like it', 'red', 'nod', 'freeze')])],
    'silver-and-gold.3': [dict(who='red', before=[('red', 'who touched my amp', 'red', 'arms', 'blank'),
                                                  ('blue', '*looks at the amp*', 'blue', 'arms', 'look'),
                                                  ('red', 'it was on 7', 'red', 'point', 'blank'),
                                                  ('two', '*it is on 8*', 'blue', 'arms', 'shrug')],
                               after=[('blue', '8 is better', 'blue', 'freeze', 'nod')])],
    'full-ride.3': [dict(who='blue', before=[('red', "it's freezing in here", 'red', 'arms', 'blank'),
                                             ('blue', '*guards the thermostat*', 'blue', 'arms', 'freeze'),
                                             ('red', 'i can see my breath', 'red', 'shrug', 'freeze')],
                         after=[('red', "i'm wearing the drums", 'red', 'freeze', 'nod')])],
}
