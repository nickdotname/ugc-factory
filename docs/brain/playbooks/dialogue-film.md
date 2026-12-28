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
| `music, room, sounds` | `wall` / `full` / `bed` (no voice) / `radio` (no voice, small and thin) / `hum` (almost away); `rain`, `wind` and a fridge's `hum`; single sounds `[second, name, loudness, left..right]` |
| `cast` | clothes, skin, hair (`cut`: long, tuft, bun, curlers), `hat`, `coat`, `robe`, `beard`, `wet`, `size` |
| `sets` | a list of pieces with places: floor, wall (`holes` for doors), window (rain), door, fridge, counter, table, chair, lamps, props, and the lights `spot`, `glow`, `air` |
| `shots` | `at`, `set`, `cam`, `act`, `props`, `hide`, `light` |

- `cam`: `from`, `to`, `fov`, `hand` (how unsteady), `focus` (a person's name, or metres), `blur`, `roll`, `jolt`.
- `act.<who>`: `at`, `ry`, `pose` (stand, kneel, one, floor, chair), `lean`, `twist`, `nod` (+ is down), `turn`, `cock`, `shrug`, `sob`, `mood`, `gaze`, `tears`
  (`[side, from, to]`), `tremble`, `open` (the mouth, when nobody sings). Hands: `lh`/`rh` a point in the room, `lb`/`rb` a point on their own body;
  `lhand`/`rhand`: fist, open, point.
- `mood`: plain, cry, plead, angry, proud, crack, tired, shut, deadpan, hopeful, soft, startled, frown, worn, wary, glad; made for the demon: grumpy, offended, munch, touched. `{91.0: angry, 92.3: crack}` turns one into the other.
- The frame is narrow: at `fov` 45 and 3 m you see 1.4 m across. A head is 0.85 m wide. Move the camera back before you turn the lamp up.

## Look, then render
    CQ_KNOBS='{"script":"door"}' CQ_BLOX_SCALE=.4 python studio/dialogue_video.py studio/songs/<song> 1 X --frames auto     # the middle of every shot, 30 s
    ... --frames 0,2.2,16.5        # film seconds          ... out.m4a --sound        # only the sound
The whole film: push to `dialogue-try` with the commit message `video door`; it lands on branch `dialogue-out`. Captions: `dialogue-<name>.txt`
in the campaign's `captions/` (four blocks or more, no asks).

## The films
- `door` (Won't Be the Same Again, 82.4 to 104.6): the white door is the fridge.
- `breakfast` (Fixation, 92.9 to 116.1): seven in the morning, a table for two and a third, tiny plate. The demon on Red's shoulder is somebody Blue cannot see,
  until he ties it a scarf. The last picture is a fresh slice on the tiny plate and four claws on the edge of the table: the first one again.

What `breakfast` added, for the next one:
- **A small demon**: `kind: imp` in the cast, `size: .25`. It has a person's joints, so poses, moods and hands work as they do for people. `seat: red` puts it on
  somebody's shoulder (`spot`: where, in his own chest's metres; write that person first in `act`), `pose: perch`, `chew: 1`, `only: arm` for a hand from under a table.
- `scarf:` in the cast is its colour, `scarf: {113.0: 0, 113.5: 1}` in `act` winds it round; `band` is the same scarf still over somebody's hands.
- Pieces: `morning` (a window by day, snow), `front` (the house from outside, frost, a breath on the glass), `snow`, `toast` (`bites` 0 to 3), plate, knife, butter, jam, clock, radio, toaster.
- `music: radio` is the band on a kitchen wireless. After the last confirmed word use `bed`, `wall` or `radio`: the singer goes on with words nobody has confirmed.
- Faces to the camera in the turn: people at a window, seen from outside, all look at us. A table is set for the camera with chairs at 40 and -40 degrees.
- A held prop is not hidden by `hide:` (it hangs on the hand). Give it `{in: '', at: [0, -9, 0]}`.
- "the 3D picture is blank: 1 colours" on a busy machine: run the same stills again before looking for a mistake.

## A told film: spoken lines, not sung (`roommates`, 2026-12-28)
FILM in a module (`studio/dialogue/<name>.py`) instead of a yaml, because most of its values are worked out: `song_from` is the record's second at film second 0, every other time is a second of the film.
- `spoken`: who, `text`, `read` (the same words with [directions]), `at`, `db`. The reading is bought once by the workflow **law-try** (a story of the same words in `townlaw_stories.py`, NOT a draft: a draft is not on its menu and another
  story is read instead), then `python studio/dialogue/keep.py <name>` takes it from the branch voice-cache into `studio/dialogue/reads/`. Roommates: 164 credits.
- **The record is never ducked**: one level from first to last (`song_db`). The voices are shaped (`VOICE_AF`), and where the sum would clip the voices and the room give way, not the song.
- `on: couch`: people sit on a thing that moves. Things held in one room go back when the room changes (`HELD`).
- New: `couch`, `freedoor`, `dream`, `shower`, `cupboard`, `umbrella`, `quilt`, `pillow`, `router`, `sandwich`, `dust`; cast `longbeard`, `belt`, `cap`; moods shocked, smug, dozy, flat, awe.
- Whole rooms at full size: ~1.5 s a frame on a runner, so 43 s does not fit the workflow's 35 minutes. Two halves, cut where the film cuts, joined after.

## The next one
**The Uber** (Subway Maintenance, 54.75 to 67.9, up to "simply bluffing"). Night, the back seat, street lamps going over a face. Red in his best shirt leans between
the front seats and tells the driver, a woman of sixty with a thermos, how well it is going: "Got a full platter, yeah I'm eating from the best plate. I'm the main
show". Cold open: he walks out of a restaurant backwards, waving, grinning; the door shuts and the grin stays a second too long. In the car the shots tighten with every
boast while things in his lap contradict him: a bunch of flowers with the price still on, two cinema tickets, one untorn. The driver's eyes in the
mirror. On "Yeah I'm talking out of nothing. I'm down in the dumps while I'm simply bluffing" the car has stopped, and the wide shot shows it never left:
the meter is at zero, the same restaurant door is behind them, and through its window a table is set for two with one chair pulled out. She pours him the lid of her
thermos. Last shot: the door again, the grin again. New pieces: a car's inside, passing lamps (a `spot` with a moving `at`).
