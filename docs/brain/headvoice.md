# headvoice: "voice in our heads", the daily series of psychedelic.station

Back to [[README]]. Style `headvoice`, **paused** until Dylan has seen episode 1 (2026-12-25). It replaces the plot of The Wrong Tea (`sixhours`, PR #658), not its drawing.

Two brothers are tripping at grandma's funeral, at the microphone, and nobody can know. Red (Santa hat) is Dylan, Blue (elf hat) is Nick. A kind voice speaks inside both their heads; it is never seen. Every film ends on "grandma was ______ / top comment gets read out loud tomorrow", and the top comment is what happens next. The joke of the series: only the viewer sees what grandma's portrait does.

- **Files**: `studio/headvoice/episodes.py` (each episode as data: lines, silences, shots, acting, how far the trip has gone, what grandma and the room do; its docstring explains the anchors such as `L9:just-.15`), `art.py` (the faces and things), `room.py` (the chapel, camera, light), `studio/headvoice_video.py` (time, captions, sound), `read.py` (the voices), workflow `headvoice`.
- **Two worlds, clear without sound**: `real=True` shots are what everybody else sees (grey wall, loudspeaker music); the rest is what they see. Each time the voice speaks the change crosses the room as a wave from the middle. During `hold` time stands still for everything but grandma: that is where the joke is, keep it over 2 seconds.
- **Captions**: cream the priest, red Red, blue Blue; the voice is thin, slanted, lower case and floats, the first time with "(inside their heads)".
- **Sound**: the song's own quiet beginning; `swell` (seconds in the song) lands on `hit`. It comes from a loudspeaker in the chapel at first and opens up with the trip.
- **What grandma can do** (`GRAN`): shake, nod, laugh, wink, gasp, eyeroll, proud, look, gone (an empty frame). **What the room can do** (`room`): breath, bow, grow, shake, petals.

**From day 2 on (Dylan, 2026-12-27: "it shouldn't just be about what they say, it should be more intense and better story/control"):** the top comment is
what HAPPENS next, not a word in a sentence. Every film: the comment happens, something real goes wrong because of it (here his hat is really gone), a big
moment on the drop (here the flight, `sky.py`), and a cliffhanger in the real room with the card "what does grandma do?" (Dylan: she drives it, not them). `aloud()` below is only the day 1 idea.
Kit: `sky=True` shots, `arms=True`, `box=True` (the casket: `knocks`, `creak`), `steal`, `surf`. Two lines added to a finished reading can be read alone
(a spare episode number holding just those lines) and joined, so the day's voice budget is not spent twice.

**Day 3 (2026-12-28, `encore.py`, song Subway Maintenance):** two real comments, "Like lebron" and "Grandma starts rapping at her funeral!". She comes out of
the casket, dunks through the wreath (her lid is the board) and raps the verse at 54.7 to 69.75 s; her portrait falls on the priest; the casket rolls off
downhill towards a wedding. No player is drawn or named beyond the comment. Kit: a shot's `do=` names a scene of `encore.py`; `rap=` (the confirmed words, the
quiet beginning, when it goes silent), `S59.6` is an anchor in the song's own seconds, `said=` are the comment cards, `fx=` the noises. From the drop on the song is as
on the record, never ducked. `granny()` is all of her, `mourner()`/`crowd()` the pews from the front.
**Voices for nothing:** voice/ep3 is joined out of lines already paid for (ep 1 cut before "grandsons", and the `voice-cache` branch: every read there names its
voice; the four voices of this series are LAWRENCE, WARREN, SAWYER, SORREL in cast.py). Look there before buying a line.

## Day 2 (under an hour)
1. Read the comments of the last film. Take the most liked one that finishes "Grandma was ..." and is kind enough to grandma; never invent one, no user name. If nothing fits, wait a day.
2. Look at it first, without voices, in two minutes: `python studio/headvoice_video.py studio/songs/wont-be-the-same-again 1 /tmp/s.jpg --frames auto --aloud "the comment's words" --gran proud`. Choose what grandma does by what is funniest against the words.
3. In `episodes.py`: `E[2] = aloud("the comment's words", says='proud', react='She heard that.', more='Keep going.', act=('grow', 1.))`. Change lines, shots or acting there if the joke wants it (`E[2]['shots'][3] = ...`).
4. The voices, on GitHub: push the branch to `headvoice-try` with the message `headvoice: ep 2 read` (about 100 to 150 credits, once; ask before spending), copy `voice/ep2` from the branch `headvoice-out` to `studio/headvoice/voice/ep2`.
5. `--frames auto` again with `CQ_KNOBS='{"ep": "2"}'`, now with the real times; then push with `headvoice: ep 2 render` (episode 1, 34 s, took 7 minutes). The film and its sheet are on `headvoice-out`.
6. Watch it once with the sound off. Dylan sees it before it is posted.

Rules: no substance is ever named or taken, no sign of a real religion, grandma is loved and always right, the priest is kind, and the top comment is the only thing ever asked for.
