# headvoice: "voice in our heads", the daily series of psychedelic.station

Back to [[README]]. Style `headvoice`, **paused** until Dylan has seen episode 1 (2026-12-25). It replaces the plot of The Wrong Tea (`sixhours`, PR #658), not its drawing.

Two brothers are tripping at grandma's funeral, at the microphone, and nobody can know. Red (Santa hat) is Dylan, Blue (elf hat) is Nick. A kind voice speaks inside both their heads; it is never seen. Every film ends on "grandma was ______ / top comment gets read out loud tomorrow", and the top comment is what happens next. The joke of the series: only the viewer sees what grandma's portrait does.

- **Files**: `studio/headvoice/episodes.py` (each episode as data: lines, silences, shots, acting, how far the trip has gone, what grandma and the room do; its docstring explains the anchors such as `L9:just-.15`), `art.py` (the faces and things), `room.py` (the chapel, camera, light), `studio/headvoice_video.py` (time, captions, sound), `read.py` (the voices), workflow `headvoice`.
- **Two worlds, clear without sound**: `real=True` shots are what everybody else sees (grey wall, loudspeaker music); the rest is what they see. Each time the voice speaks the change crosses the room as a wave from the middle. During `hold` time stands still for everything but grandma: that is where the joke is, keep it over 2 seconds.
- **Captions**: cream the priest, red Red, blue Blue; the voice is thin, slanted, lower case and floats, the first time with "(inside their heads)".
- **Sound**: the song's own quiet beginning; `swell` (seconds in the song) lands on `hit`. It comes from a loudspeaker in the chapel at first and opens up with the trip.
- **What grandma can do** (`GRAN`): shake, nod, laugh, wink, gasp, eyeroll, proud, look, gone (an empty frame). **What the room can do** (`room`): breath, bow, grow, shake, petals.

## Day 2 (under an hour)
1. Read the comments of the last film. Take the most liked one that finishes "Grandma was ..." and is kind enough to grandma; never invent one, no user name. If nothing fits, wait a day.
2. Look at it first, without voices, in two minutes: `python studio/headvoice_video.py studio/songs/wont-be-the-same-again 1 /tmp/s.jpg --frames auto --aloud "the comment's words" --gran proud`. Choose what grandma does by what is funniest against the words.
3. In `episodes.py`: `E[2] = aloud("the comment's words", says='proud', react='She heard that.', more='Keep going.', act=('grow', 1.))`. Change lines, shots or acting there if the joke wants it (`E[2]['shots'][3] = ...`).
4. The voices, on GitHub: push the branch to `headvoice-try` with the message `headvoice: ep 2 read` (about 100 to 150 credits, once; ask before spending), copy `voice/ep2` from the branch `headvoice-out` to `studio/headvoice/voice/ep2`.
5. `--frames auto` again with `CQ_KNOBS='{"ep": "2"}'`, now with the real times; then push with `headvoice: ep 2 render` (see the log for the minutes it takes). The film and its sheet are on `headvoice-out`.
6. Watch it once with the sound off. Dylan sees it before it is posted.

Rules: no substance is ever named or taken, no sign of a real religion, grandma is loved and always right, the priest is kind, and the top comment is the only thing ever asked for.
