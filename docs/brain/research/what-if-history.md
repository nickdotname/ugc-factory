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
| The moon landing where nobody can hear the drop | no air, no sound | they feel it through the boots | idea (invented crew only) |
| The Silk Road was a sample trade | every town adds a sound | it comes home a different song | idea |
| Printing: the first book was a tour poster | everybody can read by Friday | nobody can spell the band | idea |
| The Colosseum had a sound check | thumbs up, thumbs down for the mix | the lions want more low end | idea |
| The Titanic's band had an amp | - | people died there: **not made** | no |

## How ours is built
- Voice: one excited narrator (Lawrence, page `history` in studio/cast.py), ~400 characters a film.
- **The song is a thing in the story.** `BEDS` in studio/history_video.py: the same bars of the song's own stems heard through wood, through a wall, across a square, at full; every bed sits on the film's beat grid, so a cut never loses the groove. The drop is the song's own (Talk 17.09 s: drums and bass come in 10 dB up, and nobody sings for six seconds). The kick, measured in the drum stem frame by frame, moves the cones, flames, dancers and the lens.
- **Nobody is a caricature**: every people is drawn with the same head, eyes and mouth; what differs is dress, hair and one of six skin tones, mixed in every crowd. No accents, no gods, no prophets, no leaders of the last two centuries, nobody's suffering as the joke.
- **Checked facts** are in each story's `true` list with where they are from.
- **Cost**: 8-13 s a frame on a 4-core runner (540 x 960, 6 samples, two bounces, the denoiser), about 2.5 runner-hours a film over eight jobs. Halving bounces and texture octaves took it from 23 s. A film is made once and posted once.
