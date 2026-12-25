# Playbook: a verse as the dialogue of a small film

Back to [[README]] · styles: [[styles]] · how the frames are taken: `studio/animkit/kit/shoot.mjs`.

Style `dialogue`, @what.if.town (2026-12-25). Blocky people live a real scene and the words of the song are what they say to each other. It works
because it is played completely straight: no wink, no caption joke, one turn at the end. A film is **one file**, `studio/dialogue/<name>.yaml`.
A new verse is a new file. New code is only needed for a piece of furniture nobody has built yet (`PIECE` in
`studio/animkit/skills/blox/dialogue.html`).

## Before the camera
1. The verse has to be in `studio/lyrics_confirmed.json`. `python studio/lyrics.py <song> <from> <to>` prints it with its times.
2. Say in one sentence who talks to whom and why it hurts. Then find the last line's picture: the one thing that turns the scene. One joke, one feeling.
3. Four seconds before the verse with nothing said (`music: wall` is the band without the singer, as if through a wall), so that the first
   sung word is the first line of dialogue. The last shot is the first one again. 18 to 26 seconds.
4. Do not give the turn away: look at every still before it and ask what a stranger thinks this is. In `door` the handle, the counter
   and the empties are kept out of frame (`hide:`) until the fridge opens.

## The script file
Every time in it is a second of the song. `{86.7: 0, 87.2: 12}` anywhere is a value that moves; a plain value stands still.

| key | what it is |
|---|---|
| `song, from, to, verse, says, lines` | which song, the film's seconds, the sung part, who says it (`{86.0: red}`; two people: more entries), words in each subtitle |
| `music, room, sounds` | `wall` / `full` / `bed` (no voice) / `hum` (almost away); rain and a fridge's hum; single sounds `[second, name, loudness, left..right]` |
| `cast` | clothes, skin, hair (`cut`: long, tuft, bun, curlers), `hat`, `coat`, `robe`, `beard`, `wet`, `size` |
| `sets` | a list of pieces with places: floor, wall (`holes` for doors), window (rain), door, fridge, counter, table, chair, lamps, props, and the lights `spot`, `glow`, `air` |
| `shots` | `at`, `set`, `cam`, `act`, `props`, `hide`, `light` |

- `cam`: `from`, `to`, `fov`, `hand` (how unsteady), `focus` (a person's name, or metres), `blur`, `roll`, `jolt`.
- `act.<who>`: `at`, `ry`, `pose` (stand, kneel, one, floor, chair), `lean`, `twist`, `nod` (+ is down), `turn`, `cock`, `shrug`, `sob`, `mood`, `gaze`, `tears`
  (`[side, from, to]`), `tremble`, `open` (the mouth, when nobody sings). Hands: `lh`/`rh` a point in the room, `lb`/`rb` a point on their own body;
  `lhand`/`rhand`: fist, open, point.
- `mood`: plain, cry, plead, angry, proud, crack, tired, shut, deadpan, hopeful, soft, startled, frown. `{91.0: angry, 92.3: crack}` turns one into the other.
- The frame is narrow: at `fov` 45 and 3 m you see 1.4 m across. A head is 0.85 m wide. Move the camera back before you turn the lamp up.

## Look, then render
    CQ_KNOBS='{"script":"door"}' CQ_BLOX_SCALE=.4 python studio/dialogue_video.py studio/songs/<song> 1 X --frames auto     # the middle of every shot, 30 s
    ... --frames 0,2.2,16.5        # film seconds          ... out.m4a --sound        # only the sound
The whole film: push to `dialogue-try` with the commit message `video door`; it lands on branch `dialogue-out`. Captions: `dialogue-<name>.txt`
in the campaign's `captions/` (four blocks or more, no asks).

## The next two
**The breakfast** (Fixation, 96.7 to 109.3). Seven in the morning, grey light, a table for two. Red sits over a bowl he has not touched, circles under his
eyes; on his shoulder, the size of a sugar bowl, sits a small demon in a cardigan, eating toast. Cold open: an alarm clock at 6:59, three quick
looks at a kitchen where everything is set out twice, and the second place has a tiny plate. He explains it to Blue across the table, low and reasonable,
the way people explain a cousin: "They only visit me when I'm sleeping, talking to me on my shoulder like damn it's a demon"; the demon nods, wipes its mouth,
and mouths a word or two along. Blue butters his bread and does not look up. "Can't go outside, it be freezing": Red is at the window with his coat on, hand on
the latch, and cannot. Blue comes, wraps one scarf round him, then, without a word, a very small one round the demon. He could see it all along. True
feeling: somebody is staying in with him. Last shot: the clock, 6:59. New pieces: a clock and toast; the demon is a cast member with `size: .2`.

**The Uber** (Subway Maintenance, 54.75 to 67.9, up to "simply bluffing"). Night, the back seat, street lamps going over a face. Red in his best shirt leans between
the front seats and tells the driver, a woman of sixty with a thermos, how well it is going: "Got a full platter, yeah I'm eating from the best plate. I'm the main
show". Cold open: he walks out of a restaurant backwards, waving, grinning; the door shuts and the grin stays a second too long. In the car the shots tighten with every
boast while things in his lap contradict him: a bunch of flowers with the price still on, two cinema tickets, one untorn. The driver's eyes in the
mirror. On "Yeah I'm talking out of nothing. I'm down in the dumps while I'm simply bluffing" the car has stopped, and the wide shot shows it never left:
the meter is at zero, the same restaurant door is behind them, and through its window a table is set for two with one chair pulled out. She pours him the lid of her
thermos. Last shot: the door again, the grin again. New pieces: a car's inside, passing lamps (a `spot` with a moving `at`).
