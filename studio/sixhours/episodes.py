"""THE WRONG TEA, the daily story of @psychedelic.station (second version, 2026-12-24: Dylan found the first one's plot too much). A sample: nothing is live.

Two guys drank the wrong tea at grandma's funeral. Their speech is in ten minutes. In their heads, it's been four days.

Red (Santa hat) is Dylan, Blue (elf hat) is Nick, as everywhere (studio/duo.py). Episode 1 in one sentence: two guys drink the wrong tea at a funeral
and have to follow the music back out of their own heads in time for a speech, and their hands, which only tell the truth, admit nobody wrote it.

Beats: 1 an ordinary funeral, the priest gives them ten minutes; 2 two teapots, they pour the one marked WRONG TEA; 3 they sip, the room melts;
4 four days go by, outside it was seconds; 5 the goal: follow the song, give the speech; 6 the weird thing: the hands tell the truth;
7 so ask the hands the way out; 8 they run, the song gets clear; 9 they can see the funeral; 10 two doors.

Rules for the next one:
- one goal for the whole series: get back in time to give the speech. One weird thing an episode, and it must help or hurt THAT;
- the real funeral is grey and still, the inside is colour and moves: you always know where you are with the sound off;
- the clock is real: it loses one second for every second of film. The day chip is what it feels like;
- the song plays at the real funeral, so it is the way out: `near` (0 far .. 1 there) says how clearly it is heard. No scene is about the song;
- nobody but the two of them, their own hands, the priest and the mourners;
- "the wrong tea": never a drug, a brand, a dose, or a good time. Words of the song on screen only from studio/lyrics_confirmed.json;
- ends on two doors, each choice in three words or fewer, and the vote is the only thing ever asked of anybody.

An episode is a list of (who, words, shot, options). who: priest, red, blue, redhand, bluehand (a hand's words are drawn in its bubble), or None: a
picture without words, `hold` seconds long. options: hold (silence after the words), near, sung (first and last second of the song heard with its singer)."""
SONG = 'wont-be-the-same-again'
E = {1: [
    ('priest', "Dylan and Nick, your speech is in ten minutes.", 'funeral', dict(near=.75, hold=.1)),
    ('blue', "Tea?", 'pour', dict(near=.75, hold=1.15)),
    (None, "", 'sip', dict(near=.75, hold=.95)),
    ('red', "Something's wrong with this tea.", 'melt', dict(near=.55, hold=.7)),
    (None, "", 'days', dict(near=.05, hold=2.0)),
    ('blue', "How long have we been in here?", 'howlong', dict(near=.05)),
    ('red', "Four days.", 'fourdays', dict(near=.05, hold=.1)),
    (None, "", 'outside', dict(near=.75, hold=1.5)),
    ('blue', "Listen. That's the song from the funeral.", 'listen', dict(near=.22)),
    ('red', "So we follow it back, and give the speech.", 'plan', dict(near=.25, hold=.1)),
    ('blue', "You wrote the speech, right?", 'wrote', dict(near=.25)),
    ('red', "Of course.", 'course', dict(near=.25)),
    ('redhand', "He did not.", 'didnot', dict(near=.25, hold=.35)),
    ('red', "Did you?", 'didyou', dict(near=.25)),
    ('blue', "Obviously.", 'obviously', dict(near=.25)),
    ('bluehand', "Also no.", 'alsono', dict(near=.25, hold=.35)),
    ('blue', "Our hands only tell the truth.", 'truth', dict(near=.28)),
    ('red', "Great. Hands, which way is out?", 'ask', dict(near=.3, hold=.05)),
    ('redhand', "That way.", 'point', dict(near=.4, hold=.1)),
    (None, "", 'run', dict(near=.9, sung=(86.65, 89.42))),
    ('priest', "Nine minutes, boys.", 'peek', dict(near=.85, hold=.25)),
    ('blue', "Door A. Stay, and write the speech.", 'doorA', dict(near=.6)),
    ('red', "Door B. Go in now, and wing it.", 'doorB', dict(near=.8)),
    ('blue', "You pick.", 'pick', dict(near=.7, hold=.1)),
    ('red', "Either way, we'll be fine.", 'fine', dict(near=.7)),
    ('redhand', "He is lying.", 'lying', dict(near=.75, hold=1.3))]}

# What the vote opens. Same goal, one new weird thing, and it bears on the speech.
NEXT = {
    2: "A, write it: every word they write down happens in the room, so the speech has to be careful. B, wing it: the mourners can hear what they think.",
    3: "They only move when nobody is looking, and everybody at a funeral is looking.",
    4: "Every door is the same door, and each time they are a little older in their suits.",
    5: "They have each other's voices, and the speech is about something only one of them knows.",
    6: "Everything is normal, the clock says 0:30, and neither of them can tell which side they are on.",
}
CAPTION = {1: "the speech is in nine minutes.\nA: write it. B: wing it."}
WHO = ('priest', 'red', 'blue', 'redhand', 'bluehand')


def lines(ep): return [(w, t) for w, t, _s, _o in E[ep] if w]
