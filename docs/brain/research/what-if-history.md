# What if history ran on our song (2026-12-23)

Back to [[styles]] · the page: [[what-if-town]] · Dylan, on two screenshots of a reel ("What if Genghis Khan conquered the world with
house music?!", 705 likes in 4 hours): "what if town could post some stuff like this too"; and some stories "very focused on the
music ... like it becomes important to the plot".

## What such reels do (the screenshots looked at closely; articles read; Instagram itself could not be opened from here)
1. One absurd sentence, understood in two seconds: a moment everybody knows + the one modern thing that does not belong. The caption is the same sentence.
2. The figure says it to you, front, waist up, a third of the frame; big round head, small body, hands that talk, brows and mouth that act.
3. Costume carries the detail: metal with wear, fur, cloth, stitched plates. The set mixes both worlds in single objects (candles as faders, turntables on towers), so you find a new joke on every watch.
4. A crowd in soft focus that moves with the track, beams, confetti in the air: something moves in every part of the frame.
5. One or two big words at a time, white with a thick dark edge, landing on the voice.
6. The same character through many places: [one such reel](https://alici.ai/formulas/media/jboogxcreative/0aff5095-cfa9-5ff7-ada7-7d9c7648bb64-surreal-puppet-hip-hop-ai-video) (a third party's analysis) runs under 35 s through five or more places with toy-like texture.
7. [History the viewer already knows](https://www.techeblog.com/chloe-vs-history-story-behind-the-scenes-creator-jonathan-laramy/) saves the set-up: a series that walks one figure into famous days passed a million followers in a year; its best known film is the Titanic one.
8. What we do that they mostly do not: a story with a consequence nobody expects, true details as jokes, and an end that is the first picture again; and the song is inside the plot, not under it.

## Twelve premises
| premise | rule | consequence | made |
|---|---|---|---|
| **The Trojan horse was a speaker** | the bass is what they let in | nobody fights; Helen is with the band; a bigger horse knocks | film 1 |
| **The pyramids were built on the beat** | one kick, one block | the song stops one block early: the top is still missing (true) | film 2 |
| The Vikings only raided for vinyl | past the gold, to the records | nobody owns a player | script |
| The Great Wall was an equaliser | every tower a fader | the army it keeps out is the front row | script |
| The snare before fire | a rock on two and four | fire is a mistake of the drummer's, and nobody looks at the drummer | script |
| Newton's apple was the drop | it builds for a year | everything lands at once, at the same speed | script |
| The Mona Lisa is listening to something | she only smiles in the chorus | the whole museum leans in | idea |
| **The first moon landing was a rave** | no air, no sound: they feel it through the boots | the footprints are not theirs: somebody raved there first | film 4 (invented crew only) |
| **The Tower of Pisa leans because of the bass** | a party a floor, until one guy pushes the bass to one side | nobody there is posing for a photo: they are holding it up | film 3 |
| The Silk Road was a sample trade | every town adds a sound | it comes home a different song | idea |
| Printing: the first book was a tour poster | everybody can read by Friday | nobody can spell the band | idea |
| The Colosseum had a sound check | thumbs up, thumbs down for the mix | the lions want more low end | idea |
| The Titanic's band had an amp | - | people died there: **not made** | no |

## Three more to pick from (scripts written in studio/history_stories.py, nothing drawn, no voice bought)
1. **What if Stonehenge was a drum kit?!** (`stonehenge`, Talk) They drag the stones for miles and nobody asks why. One guy taps one and it rings. So they stand them in a circle: snare, tom, tom, bigger tom, and fifteen hundred years of sound check follow while the sheep fold their ears down. Midsummer, sunrise, one stick in the air: the drop, and the whole hill jumps. Today nobody knows what it was for. The sheep know.
2. **What if goats found coffee and the drop?!** (`goats`, Notta Problem) The old legend of the herder and his dancing goats, told as a legend. One very calm goat eats one red berry: an ear moves, a foot, all its feet. Goats tell everybody. The hill goes quiet, too quiet, and then forty goats on two legs. Today you need two cups to answer an email. The goats need one.
3. **What if they shipped a giraffe to China for the high notes?!** (`giraffe`, Talk) The palace choir has lows and mids and no highs, so the biggest ships in the world go looking and come home with a giraffe (one really came, in 1414). It does not fit the door, then not the room. The court leans in, it opens its mouth, and out comes the lowest note anybody ever heard: the drop. They order a taller one. (The emperor is never shown.)

Also scripted: `vinyl`, `wall`, `snare`, `apple` (Newton: it builds for a year, then everything lands at once). A `true` line that says "check" has not been checked yet: check it before staging.

## Making the next one
1. Dylan picks. Check the facts in the story's `true`, put a source on each.
2. Stage it: `studio/history/<story>.py` with a `SHOTS` table (copy troy.py's shape), its sounds in `cues.py`, `staged=True` in the script, the name in tests/test_history.py.
3. Push to `whatif-history-try`, first line of the commit message: `stills <story> auto .5` (buys nothing), look, then `voice <story>` (one paid read, kept for good on `voice-cache`; changed words are bought again), then `video <story>`. Results: branch `history-out`.
4. A part failed? `mend <story> <run id> <parts>` draws only those and joins them with the rest; `mend <story> <run id>,<run id> none` only joins (artifacts live three days).
5. It stays off (`paused`, `per_night: 0`, `live=False`): a film goes out by hand after Dylan has seen it.

## Films 3 and 4 (2026-12-24): what was learnt
- `pisa` (studio/history/pisa.py): one man in a yellow cap in every shot and every century carries the plot without a word of explanation. The tower is eight floors that bend one by one (`Pisa.frame(root, lean, bend, k)`), and its lit arches are the level meter.
- `moon` (studio/history/moon.py): the title turns on its own word: "the FIRST moon landing" at the start, "somebody raved here FIRST" at the end, over the same picture with one helmet open.
- An Italian workman with a red cap and a moustache is somebody else's character: hence the yellow felt cap, the beard and the apron. A round planet with little people standing straight out of it looks like a virus: they stand upright instead.
- A cone needs its box 1.4 radii behind it (`cabinet`, `cab`), or the box's front hides it whenever the kick is at rest.
- `said()` takes the first word that contains the letters: ask for SIDE, not ONE, when the line also says "one guy".
- `python studio/history_video.py ... --frames` runs on two cores in 2-6 s a still at scale .25 with `CQ_BPY` set to a Python that has bpy: look at every shot at its start, its middle and its end before the runners draw anything.
- Look at the finished film frame by frame in numbers, not only at its sheet: in `pisa` a wall came out pure black for the last six frames of one part, on that runner only (the same frames drawn again were fine). The share of near-black pixels jumped by a third from one frame to the next; `mend` the part.
- The try workflow draws four parts at a time (`max-parallel`): about 48 minutes a film from the push, 2.3 to 2.6 runner-hours.

## How ours is built
- Voice: one excited narrator (Lawrence, page `history` in studio/cast.py), ~400 characters a film.
- **The song is a thing in the story.** `BEDS` in studio/history_video.py: the same bars of the song's own stems heard through wood, through a wall, across a square, at full; every bed sits on the film's beat grid, so a cut never loses the groove. The drop is the song's own (Talk 17.09 s: drums and bass come in 10 dB up, and nobody sings for six seconds). The kick, measured in the drum stem frame by frame, moves the cones, flames, dancers and the lens.
- **Nobody is a caricature**: every people is drawn with the same head, eyes and mouth; what differs is dress, hair and one of six skin tones, mixed in every crowd. No accents, no gods, no prophets, no leaders of the last two centuries, nobody's suffering as the joke.
- **Checked facts** are in each story's `true` list with where they are from.
- **Cost**: 8-13 s a frame on a 4-core runner (648 x 1152, 6 samples, two bounces, the denoiser), about 2.5 runner-hours a film over eight jobs. Halving bounces and texture octaves took it from 23 s. A film is made once and posted once.
