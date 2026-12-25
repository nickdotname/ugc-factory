# Playbook: a film that the song leads

Back to [[README]] · the kit and the script file: [[dialogue-film]] · styles: [[styles]].

Dylan, 2026-12-24: "what if town needs to have some that are more focused on the song. The way the stories have moments where ur just hearing
the song and it's pretty purposeful". Style `dialogue` with `led: song` in the film's yaml. Nobody says the verse to anybody.

## How to make one
1. **Make the song a thing in the story.** Somebody plays it, stops it, misses it, puts it back on. Then a change in the sound is a change in the plot.
2. One spoken line at most, in the first three seconds. After it nobody talks.
3. Write the bars down first (the table below), with the confirmed words, and give every sung line a picture of what it says.
4. Take the sound away before the big moment. `broom` has two seconds of a clock, four of the singer alone, a knock, and then the band.
5. A whole number of bars, and a last picture that is the first one.

## What the page can do for it
- `music`: `voice` (the singer alone, in a dark room) and `'off'` (in quotes: yaml reads a bare off as false). The singer only where the words are confirmed.
- `shout: [{who, at, file, words, floor}]`: a line really spoken, read once by `studio/dialogue_read.py` into `studio/dialogue/reads`; `floor`: from then on it is heard through one.
- `groove: 0..1.5` in `act`: a dance on the song's own beat grid, no keys needed. `move`: pump, up, wide, hips. `hop` on a prop and `swing` on a lamp follow the same grid.
- `in: she.body` hangs a thing on somebody (a dancing partner); `fly: [t0, t1, from, to, height, turns]` throws it.
- `words`: confirmed words as paint or light on something in the scene, each when it is sung (`of`, `rows`, `page`, `light`). A wrong count stops the render.
- Pieces: broom, bed, nightstand, deck (a record player), stand, pot and shards, dust, moonwin, shell (a house cut open), town, swinglamp, picture.
- `hide: ['up_*']` hides everything whose name begins so: one house, three flats, and each shot draws only its own (lights too).

## `broom`: the three premises
1. **The broom (chosen).** What if you complained about the music, got silence, and the silence was worse? A woman bangs on her ceiling, the
   record stops, she lies awake beside an empty pillow, and then she knocks again: shave-and-a-haircut. Two stomps answer. The record goes back
   on and two lonely people dance the same dance with a floor between them. Then somebody bangs from below: the first picture again.
2. **The Uber** (Subway Maintenance, 54.7 to 67.9): a man tells his driver how well the date went; the wide shot shows the car never left.
   Good, but it is a talking film, and the page has two of those booked.
3. **The last window** (Fixation, 96.7 to 109.3): one lit window in a sleeping town, and one more lights with every bar. Pretty, nobody to care about.

Why 1: the song is a thing in the story (muffled, stopped, missed, put back on), so every change in the sound is a change in the plot.

## `broom`: the window, Won't Be the Same Again, 75.64 to 101.35 (15 bars at 140, 25.7 s). A bar is 1.714 s, a beat 0.4286 s
The bass leaves the record at 79.07 and is back at 84.2; the confirmed words run from 73.75 to 85.55 and from 86.65 to 98.8.

| bar | song s | what is heard | picture |
|---|---|---|---|
| 1 | 75.64 | the band through a ceiling; bang, bang, bang on the beat | a broom hits a ceiling; down the handle to her face: "Some of us are trying to SLEEP!" (the only speech) |
| 2 | 77.35 | the band in his room | upstairs he freezes mid-step, looks at the floor, lifts the needle |
| 3 | 79.07 | **nothing.** A clock | she nods: good. Bed, lamp off |
| 4 | 80.78 | the clock, then the singer alone, 81.65 | "I'm stuck awake at night" in the moonlight on her blanket. Eyes open. The other pillow is empty |
| 5-6 | 83.35 | "can't even listen to my thoughts anymore" | she is up again with the broom, and knocks: 83.78, 84.21, 84.42, 84.64, 85.07 |
| 6-7 | 85.49 | silence, then two stomps on 85.92 and 86.35 | he has been sitting in the dark by the record player. He answers. Needle down |
| 7 | 86.64 | **the whole band** "I'm crying" | light; she is, and laughing |
| 7-8 | 87.35 | "we could have been so much more" | the house cut open: she dances with the broom, he with the coat stand, one above the other; the words are on the floor between them |
| 9 | 89.35 | "Baby girl you threw it away" | she throws the broom away |
| 10 | 90.86 | "and you'll be regretting that" | it hits the flower pot, which lands on "regretting"; she winces |
| 11 | 92.93 | "I don't care, I don't ..., I don't care" | a shrug on "care"; both go wild; down through the house while the windows of the town light on the beat |
| 12-14 | 95.57 | "every night I'm sitting here trying not to get another beer" | the man below them, dust on his head; the bottle walks towards him with every thump |
| 14-15 | 98.9 | the band through a ceiling again | he reaches for a broom. Bang, bang: the first picture |

The song carries: 79.07 to 86.6 (7.5 s, silence into the voice alone) and 86.64 to 98.9 (12.3 s, the whole band). Nobody speaks after second 2.4.
