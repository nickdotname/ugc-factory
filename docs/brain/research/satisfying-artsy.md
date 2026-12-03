# Satisfying: what makes a clip "oddly satisfying", and what each artsy page now tries

Research and build notes, 2026-12-02. Asked by Dylan: "make some of those artsy accounts satisfying etc so they grab your
attention best." Scope: @psychedelic.station (psy), @tiny.code.loops (tinycode), @fourier.reveal (reveal),
@zoom.into.art (zoom), @physics.bounce.lab (fluid). Not @digital.petri.dish (its own satisfying renderer, separate work),
not the text, band, illusion, ascii or what.if.town pages. Back to [[styles]], [[learning]], [[research/openers]].

## What the numbers already said (cqdash/data.json, studio/weights.json, 2026-12-02)

| account | what won | what lost | in common |
|---|---|---|---|
| tiny.code.loops (24 posts) | plasma 2,100, metaballs 1,456, rose 1,118, attractor 592 (all since the typed opener) | lissajous 118, galaxy 115, thin line programs | a dense field that fills the square; short cuts (`cut: short` 0.63 vs tight 0.49); palette neon 0.68, trail 0.8 |
| fourier.reveal (11) | Finland 1,476, Iran 1,340 | every other country 163-194 | a shape you can name, recognisable by ~3 s, a quick resolve; the rest flat |
| physics.bounce.lab fluid (22) | guitar 1,558, plane 1,280, headphones 1,218 (vorticity) | cylinder, title, smoke 131-166 | a thing you know at a glance, big clear motion; skip 39-50% vs 55-67% on the floor |
| psychedelic.station visualisers (52) | kaleido 144 (14 shares+saves), tunnel 140 | everything: median ~45 views, skip 75-90% | nothing wins; the visualisers have no process and no end, the fact reels carry the account |
| zoom.into.art | no posts with numbers yet | | |

Common thread of every winner: **a recognisable thing, a visible process, a resolution** (the shape is named, the
square fills, the vortex street forms). The losers are the open-ended loops with nothing to wait for.

## What makes a clip satisfying (sources)

- Completion: a 2017 study found unfinished tasks cause discomfort; "completion also seems to appeal to some
  psychological need", and satisfying videos show things finished. Also symmetry (people prefer it, though "it's not
  really clear why") and watching a process people rarely see (Live Science, quoting media psychologist Jessica Gall
  Myrick: https://www.livescience.com/62091-oddlysatisfying-videos-satisfying.html).
- The genre (Wikipedia, https://en.wikipedia.org/wiki/Oddly_satisfying_videos): domino runs, slime, soap cutting, paint
  mixing, hydraulic presses; explanations offered: preference for symmetry, pattern and repetition, interest in how
  materials behave, ASMR-like triggers, everyday things made "hyper-real".
- Andreas Wannerstedt (@wannerstedt, the best-known maker of satisfying 3D loops, nine volumes of "Oddly Satisfying"):
  "perfectly looping", physics with "a slightly abstract twist", tactile materials (metal, stone, wood, slime, marbles,
  sand), and sound design that matches the visual triggers (Vice:
  https://www.vice.com/en/article/3keamw/andreas-wannerstedts-oddly-satisfying-animations-are-internet-gold). The Irish
  Times on "visual ASMR": "a self-soothing element to the order, repetition and seamless fluidity"; "a portal into the
  perfect world of physics, movement and predictability"; others in the niche: Oscar Petersson, arc4g, extraweg
  (https://www.irishtimes.com/culture/art-and-design/visual-asmr-the-weird-online-world-of-hypnotic-loops-and-satisfying-sounds-1.4525192).
- YouTube's own trend post: kinetic sand crunch, wooden balls dropping into a glass, slime, a pool cleaned in symmetric
  lines ("Clean lines!!"); 32 billion US views of oddly satisfying videos in Jan-Sept 2023
  (https://blog.youtube/culture-and-trends/youtube-oddly-satisfying-asmr-videos/).

Our checklist from that, for a picture page:
1. **A process with a perfect, visible end state** (filled, closed, aligned, complete), reached inside the video.
2. **Order from chaos** (scattered -> symmetric), or **precision fits** (a piece seats itself, a level reaches the brim).
3. **Each step on the beat** (the hit IS the trigger: our sound is the song, so sync the visual hits to its grid).
4. **Something to measure progress by** (a % full, a count, a wave front) so the end is anticipated.
5. **Seamless loop** where the format allows (the end flows into frame 0).
6. Tactile-looking materials (paint, sand, tiles, glass) over abstract glow.

## What was built (each a knob value; learn.py scores it; nightly leans to what wins)

| account | knob = new value(s) | what it does | satisfying because |
|---|---|---|---|
| tiny.code.loops | `program` = `tiles`, `seeds` | tiles: a 12x12 10 PRINT maze, half the diagonals the wrong way; a wave from the middle flips each wrong tile over like a card until the whole square is perfect diamonds (9 lines). seeds: 1,200 seeds fly in one after another and land on the golden-angle spiral until the sunflower disc is full (9 lines) | chaos -> order, domino run, finished state by ~5 s of picture; the code is still the code run |
| fourier.reveal | `finish` = `flood` (vs `fade`) | when the 150 circles close the loop: a flash ring from the pen, then the real outline fills with colour from the bottom up, a wavy surface rising to the brim in 0.8 s, then the name | the final stroke lands exactly, then the shape fills to the line |
| zoom.into.art | `build` = `tiles` (vs `none`) | the work starts as 20 scattered pieces that snap into place one after another with a small overshoot (the piece holding the detail last), a white flash round the frame when whole, then the dive on the next beat (~2.3-3.2 s) | precision fit + completion; also moves from frame 1 (zoom's frame-0 audit: static until 1.5 s) |
| psychedelic.station | `field` = `mandala`, `pour` | mandala: ~24,000 points scattered over the frame snap ring by ring (one ring a beat) into a sym-fold rosette, which then breathes on the kick, and fly back to their frame-0 places in the last 0.45 s (a seamless loop). pour: paint drops land in the middle on the beats and push the older paint into rings (exact marbling map), then two sym-tine strokes pull the bullseye into a sym-petal flower | order from chaos, symmetry, on the beat; paint-marbling is one of the genre's staples |
| physics.bounce.lab | fluid `scene` = `pour` (vs `tunnel`), with `vessel` (flask, bottle, guitar, bulb) and `paint` | paint poured into a glass vessel until it is exactly full: a falling-liquid cellular automaton (said on screen; not Navier-Stokes), a new colour every bar so it stacks in layers, the stream following the kick; "N% full" counted from the grid; exactly as many cells are poured as the vessel holds, so the last cell lands in the top of the neck, the glass flashes, and the top line becomes "full on bar N. not a drop spilled." | fill-to-the-brim, layered colours, a measurable progress bar, nothing spilled |

All new picks are on their own dice where they could change old seeds (psy field draw, reveal finish, zoom build, fluid
scene), so the rest of each renderer's knobs come out as before for the same seed. Every opener keeps working (fluid
pour's typed line is `$ pour --paint --into <vessel>`).

## What to watch (the numbers decide)

- `knob:program` tiles/seeds vs plasma/metaballs/rose on tiny.code.loops; `knob:finish` on fourier.reveal; `knob:build`
  on zoom.into.art (its first posts); `knob:field` mandala/pour vs the visualisers on psychedelic.station (if they beat
  ~45 views median and 75%+ skip, consider more satisfying fields and fewer visualisers); `knob:scene` pour vs tunnel on
  physics.bounce.lab (tunnel's guitar/plane/headphones are the bar: 1,200-1,560 views).
- Skip rate (`held`) first: a satisfying video should hold the first 3 s because the process has visibly started.

## Ideas not built

- Sound: Wannerstedt's clips sync clicks/thuds to each visual trigger. Ours carry the song, so the triggers sit on the
  song's hits instead; a quiet sample layer (a click on each tile landing) would change the Reel's sound and its
  `audio_name` credit, so it is not done.
- tinycode: circle packing until full, a sort visualised in colour, a tile wave that loops back to the maze.
- reveal: the fill as sand grains (pour_sim inside the outline) instead of a liquid surface.
- zoom: a Droste loop (the work inside its own detail) would alter the artwork; not done.
