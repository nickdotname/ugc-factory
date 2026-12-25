# Playbook: the next day of "the comments are the mayor"

Back to [[README]] · styles: [[styles]] · how the frames are taken: [[direct-capture]].

@what.if.town, style `mayor` (approved by Dylan 2026-12-24). Day 1: the mayor quits, a note says "the comments", everybody walks backwards
from noon. Every day after: **the top comment becomes the law, the town lives with it for about 20 seconds, one thing goes wrong.** Made by
hand from a real comment; the nightly target stays paused.

| what | where |
|---|---|
| the days, as data | `studio/mayor_days.py` (`STORIES`, `LAWS`, `NOON`) |
| laws, people, props, shots | `studio/animkit/skills/blox/mayor_kit.js` (`LAWS`, `BITS`, `DO`) |
| the renderer | `studio/mayor_video.py`, on townlaw_video.py's timing, sound and capture |
| the reads | `studio/mayor_reads/<day>.mp3` and `.json` |
| samples | push to `mayor-try`; results on branch `mayor-out` |

## The comment
The most liked one that can be done and hurts nobody. Never invent one, never show a username. No real person, party or brand. When the top
one cannot be shown, take the next and say so in the PR.

## A day in under an hour
1. **Find the law** in the table below. It is there: go on. It is not: "A new law", about 20 minutes.
2. **Copy `example`** in `STORIES`, name it `ep2`, take `draft` out. Set `mayor`: `no` and `law_text` (the law on the paper, `|` breaks a line, up to
   five lines), `next` (the number on the empty law at the end).
3. **Write six to eight lines**, 40 words or fewer. Blue says the law, flat. Red asks the question the viewer has. The law starts at noon, on
   the drop. Two short looks at the town living with it. One thing goes wrong. Red's last question, Blue's calm answer, the stamp.
4. **The read**: about 150 credits, ask the coordinator first. Same voices as day 1 (Blue = Warren, Red = Drew, page `townlaw` in studio/cast.py), one
   dialogue with timestamps; put the mp3 and its json in `studio/mayor_reads/ep2.*` and set `read='ep2'`. The json is ElevenLabs' answer as it
   came (`alignment`, `segments`); a line that differs from the day's text stops the render. Without `read`, the runner buys the lines
   one by one from cast.py and uses them.
5. **Put people on the street** (`who`, below). Stills: `CQ_KNOBS='{"story":"ep2"}' CQ_BLOX_SCALE=.5 python studio/mayor_video.py
   studio/songs/myth-of-sisyphus 1 X --frames auto` (20 seconds on this machine). Look at every one at phone size.
6. **Render**: commit, `git push origin HEAD:mayor-try` with the message `video ep2`. Take the one file from `mayor-out` through the contents or blobs API.
7. A caption bank `campaigns/lowpoly_stories/captions/mayor-ep2.txt` (4 blocks or more, no asks), the tests, a line in [[log]], a PR. After it is
   posted: `shown='date'` on the day.

## Laws the town can already live under
`python studio/mayor_video.py laws` (or `laws float,lava`) draws one still of the same street under each; on the runner, `laws all`.

| law | a comment that asks for it | what you see | what can go wrong |
|---|---|---|---|
| `backwards` | everybody walks backwards | the town rewinds, clock and all | day 1 |
| `float` | gravity is optional | people, dog and bus drift up, each to its own height | Red does not stop: `{'k': 4}` |
| `whisper` | everybody whispers | tiptoes, a finger on the lips, "shh" | the band has not heard: `{'law': 'none'}` |
| `dogs` | everyone is a dog | every person a dog in their own shirt; the dog walks a man | Blue is still a man |
| `lava` | the floor is lava | the ground glows, everybody jumps between two crates | Grandma is too good at it |
| `tiny` | everyone is tiny | people a third of their size, pigeons not | the pigeons have noticed |
| `bighead` | everyone has a huge head | heads 2.3 times as big, on the kick | doors |
| `upside` | walk on your hands | the street upside down | the ice cream |
| `dance` | nobody may stop dancing | everybody and everything on the beat | robber and policeman |
| `freeze` | nobody may move | statues | the bus had already set off |
| `slow` | everything in slow motion | a sixth of the speed | one runner never heard |
| `hop` | you may only jump | one hop every two beats | the bus hops on the other beat |

Anybody can live by another law than the rest: `['blue', -2, 6, 0, {'law': 'none'}]`. That is most of the "goes wrong" jokes.

## Who can be on the street
`[bit, x, z, speed, {options}]`; x as it is when the shot starts (or at noon, with `at='noon'`), speed below 0 goes left. Lanes (z): 5 to 12 the near pavement,
-3 to 3 the road, -7 to -5 the far pavement in front of the shops. A phone shows about x -4 to 4 at 20 metres.

`band` (four, marching), `dogwalk`, `bus`, `hen` (crosses the road: its speed is along z), `pigeons` (`n`), `flier` (its second number is height), `robbery`, `jogger`, `gran`, `post`, `cone`,
`balloon`, `chef`, `man` (`n`: c0 to c15, doc, mom, ref), `red`, `blue`. Bus, dog, hen, balloon and band exist once: one of each a shot.

## Shots
`office`, `asks`, `note`, `laws`, `turn`, `flip`, `ohno` are day 1's. For every day: `lastlaw` (the law held up; `by`), `noon` (from the clock to the street, through the
drop, one take), `street` (`cam`: [from, to, look from, look to, field of view]), `stamp` (the empty law; `ev`: when it lands).

## A new law
One entry in `LAWS` in mayor_kit.js, one line in `LAWS` in mayor_days.py (a test holds the two together), one row above:

```js
name: { clock: (a) => a,                     // how the town's own time runs, a seconds after noon: -a back, 0 still, a * .2 slow
        who: (q, o, a, i, t) => { ... },     // a person: q.x q.y q.z where, o.pose o.face o.s o.rz o.ry o.tag o.head how; i which one, to make them differ
        thing: (q, a, i, t) => { ... },      // bus, beasts, balloon: q.x q.y q.z q.rx q.ry q.rz
        street: (p, a, t) => { ... } }       // the place itself (lava switches a floor on)
```
A pose it needs goes in `Object.assign(POSE, ...)` at the top of the file. Ease it in with `ease(a)`: the second it begins is the joke.

## The song
Myth of Sisyphus, 41.176 s: three hits (40.288, 40.498, 40.727) on which the clock strikes and everybody stops, a held breath, then the whole
band. The seven quiet seconds before it carry the talking. Another song needs its own `cue` and `strikes`, measured in the drum stem
(`townlaw_video.drum_hits`), and as quiet a run-up.
