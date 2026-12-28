# Backlog

Back to [[README]]. Ideas and half-built work, with enough detail to pick up. Newest first.

## Open PRs (waiting for a merge)
- #92 the three instrumentals in rotation · #93 fission (math.explainers) · #94 NYC facts + own-clip inbox
- #75 fresh subjects · #79 ASCII goldfish · #80 fluid sims (physics). All merge
  cleanly as of 2026-11-23.

## Next
- **nycfeel, after pass 7** ([[reviews/2026-12-17-nycfeel-engine]]): new places for missions and cutscenes so they
  don't lean on the bodega (a barbershop, the inside of a cab or a car, a bus, a fire escape, a deli case and grill
  behind the counter); a parade (flags, barricades, a float) and a street fair; Chinese/Korean signage for Chinatown and
  Flushing (needs a CJK font in the repo, ~16 MB); trees that change with the season (bare in December, orange in
  October); more scripts per cutscene scene (written to the neighbourhood); a close two-shot on the stoop so its cutscene can come back (`CUTSCENE_OFF`); a car-ride route over a bridge; more mocap: a workflow_dispatch job to pull Quaternius' CC0 Universal Animation Library into a release (itch/opengameart can't be reached from a session), sitting and phone-call clips, turns and starts/stops from CMU 69_13 and 131_01, finger poses (the ped rig has no fingers).
- **Account ideas from the same day** (each needs an Instagram account made on the phone and a tester invite; four
  token slots are free, `IG_TOKEN_5`…`8`):
  - *Reveal* ("can you guess it?"): **built 2026-11-26 for countries** as circle_atlas ([[ready-pages]]). Still open: animals, instruments, everyday objects (need our own outlines).
    Original note:: a closed outline drawn by Fourier epicycles with N = 3, 5, 8, 20… circles, the
    error falling as N grows, the answer at the end. Our subjects only: animals, instruments, countries, everyday
    objects (the reference used Pokémon, which we cannot draw). `studio/mathviz/fourier.py` already draws
    epicycles. Difficulty tags are fine; "only true fans" / "you're a genius" lines are not.
  - *What if* (a question, then a small 3D scene that plays it out with one live number): "what if the ocean froze
    for 5 seconds", "what if a 1 km asteroid hit 50 km away". Voxel scenes like `studio/pixelviz/`. Every number
    shown must be computed (a shockwave's arrival time from the distance and the speed of sound), not made up. No
    real people (the reference used a pop-star figure).
  - *Choose a world* ("choose a planet, you must survive one year"): four numbered worlds, a countdown, then a
    walk through each with a pixel caption. Fits retro.vibes.arcade today, from clips already in `retro-library`.
  - *Stare illusions* (afterimage, motion aftereffect, lilac chaser): **built 2026-11-26** as stare_lab ([[ready-pages]]). Still open: a Troxler-fading page, an Ames window.
  - *Marbling* (ink drops, combs, stirs by exact equations): **built 2026-11-26** as ink_marbling ([[ready-pages]]). Still open: a slow 'make the pattern' series (one stroke per beat for 40 s), drops placed by the melody's pitch.
  - *Measured illusions* (size, straightness, grey; asked then measured): **built 2026-11-26** as ruler_says_no ([[ready-pages]]). Still open: Zollner, Delboeuf, Adelson's checker shadow, a 'level 2' with two illusions stacked.
  - *Colour illusions* (one colour that looks like two, proven with hex codes read off the frame): **built 2026-11-26** as colour_lies ([[ready-pages]]). Still open: the `cast` kind in studio/hue_video.py (shaded balls behind a cyan or blue filter, the middle ball R = G = B) is drawn but the ball just reads grey; needs a busier scene (fruit, many objects) and a milder filter before it fools anyone. Also: Kitaoka-style same-colour spirals, the watercolour effect, neon colour spreading.
  - *Impossible objects* (built in 3D, seen from the one angle where they close, then turned): **built 2026-11-28** as one_angle ([[ready-pages]]): Penrose triangle and cube chain. Still open: a real Penrose-stairs loop (columns stepping up around a square whose climb lies on the line of sight), an Escher cube with one beam cut, an impossible 'U' frame; beams with a groove or two tones.
  - *Magic eye* (an autostereogram of our own shape, solved by shifting a copy one repeat): **built 2026-11-28** as hidden_depth ([[ready-pages]]). Still open: animated ones (the shape moves on the beat, a 'level 2' with two shapes at two depths), hidden words, shapes drawn from the song's own title.
  - *Turing patterns* (reaction-diffusion grown live from drops, then scratched and regrown): **built 2026-11-28** as two_chemicals ([[ready-pages]]). Still open: one number changed mid-video (spots -> stripes at F .037, k .065 -> .060 morphs cleanly; most other single changes kill the pattern), drops placed by the melody, a pattern grown on a shape (a fish, a shell).
  - *Harder levels* for rotation.illusions ("level: hard ++++": more dots, two shells turning against each other).
  - *Same prompt, four models* (a drawing made by code from each of several AI models, side by side): only if each
    panel is really that model's output. Not from our renderers with model names on them.
- **Formats from Dylan's inspiration reels (2026-11-24).** Each must be our own version: our pictures, our wording, no
  "comment if you got it", no "follow for part 2", no invented statistics ("only 1% can").
  - *Sorting race that unscrambles a picture* (quick sort vs merge sort on the same shuffled image, side by side):
    the Algorithm Races account, on top of #77. Pictures: public-domain paintings or our own renders.
  - *Pause at the right time* (a moving thing and an outline it fits for a few frames): the 8-Bit Tests account, in
    our own pixel scenes. Not Minecraft or any other game's footage.
  - *Every triangle splits into four, how small can they get* (a shape that subdivides on the beat, with a counter):
    math.explainers.
  - *How close can X get* (a distance halved again and again, the scale named at each step, down to atoms; the
    picture at each scale is drawn procedurally): math.explainers. The biggest build; facts need sources.
  - *10 cuts vs 1,000 cuts* (a solid sliced into more and more pieces that spill out, with a piece counter):
    physics.bounce.lab.
- **More pixel worlds** for ascii.terminal.dreams (studio/pixelviz/): each is a
  ~140-line voxel scene whose action lands on the song's hits. Built: bridge, court, hoops, subway. Candidates from the album:
  dorm room at night, lecture hall, rooftop, laundromat.
- **Illusions account** (asked for 2026-11-23, after an account of spinning dot-cloud animals): `studio/illusion_video.py`
  is the renderer, not registered anywhere yet. Four kinds (a dot cloud whose direction of turning is undecided and
  that the video flips for you; the same as a flat shadow; flat circles that read as a cone; a wheel that seems to
  reverse at 30 frames a second) over eleven shapes of our own. More turning effects to add: a window that seems to
  swing (Ames), a mask that seems to bulge both ways, a barber pole, a Necker cube with one face lit, counter-turning
  rings of dots that read as a cylinder. Needs: the Instagram account (operator), a Facebook Page (the Page limit
  comes first), then playbooks/add-account. No "comment which way" lines: questions only.
- **Band in real places (scene style)**, inspired by dev_lemons but our own: three worlds — EDUCATION school places
  (AI-made plates: hallway, classroom, gym, bus; lyrics chalked on the board, yearbook portraits), psych-rock
  landscapes (AI plates, marker-scrawl lyrics), NYC film look (our NYC clips, matched light, subtitles). No letterbox,
  italic lyrics, laptops, handhelds, billboards or pixel waves (her signatures). Needs the Kaggle image library.
- **More band footage** for the cut-out and scene styles: only Fixation, Won't Be the Same Again, Full Ride and Notta
  Problem have dance clips in `studio/lofi/index.json`, so those two styles only ever play those songs.
- **Math "curves in love"**: two curves (y = x and y = x − sin x, etc.) drawn as characters that chase, meet and
  part on the beat; captions as their dialogue. Ref: ilkeveaksiyom.
- **Real modern NYC clips**: Nick's own via the inbox ([[footage]]); a free Pexels API key would add licensed
  stock (needs a `PEXELS_KEY` secret and a `pexels()` source in footage.py).
- **Vintage frame check**: run a small image classifier over a few frames of each silent-film clip at fetch time
  and drop caricature / unsafe frames that metadata can't catch.
- **NYC animated facts from NYC Open Data** (live numbers: 311 calls, subway ridership) instead of the fixed list.

## Account ideas (from the 2026-11 research)
More faceless niches, one format per account: gaming (other games we record), more visualisers, historical events
animated in a distinct style. Don't merge formats into existing accounts; make a new one ([[add-account]]).

## Conversion follow-ups (2026-12-07)

- Show `repost` (data.json) on the dashboard page: a "Repost by hand" tab with the mp4 links (today only in `cqdash/repost.md`).
- Once `knob:credit` has a winner (LEARNED.md), make it the default; if `end` or `both` wins, also raise the small line on
  the 26 px styles (angle, depth, ebru, hue, measure, stare, turing, reveal) to 30-32 px and move turing/depth/angle's
  credit (y 1590-1650) inside the safe area.
- If Instagram answers `follows` / `profile_visits` for Reels on some accounts, the `fans` share (15%) can go up.
- The band styles (band, producer, lofi, cursor, cutout, mv) have no `credit` knob: they post on the band's own accounts.

## From the 2026-12-15 review ([[reviews/2026-12-15]])
- ~~"The horses are not moving at all"~~: built 2026-12-15 as `still` ([[styles]]); live the same day.
- **rubberhose.radio** needs pictures of its own: a rubber-hose character animated in code to the song (bouncing knees
  on the beat, pie eyes, a loop per bar). Until then it is off.
- **The notes pages** need a text format with a reason to read to the end, tried on one page first.
- **zoom.into.art**: "find the detail" (the painting, a countdown, then the zoom to what you missed).
- **earth.data.live**: more satellites and quakes scenes; it converts views to followers better than any page.
- Reading the blind pages' views off their profiles is a manual job; it stops being needed when the ten tokens are
  generated again.

## Stem formats for close__quarters (2026-12-15, after a friend's reel)
- `breakdown` is live ([[styles]]). Dylan (2026-12-15): vary it a lot, and he liked the 3D sprout crowd of the first
  `sides` cut ("it just wasn't the right sound"). So: a `look` knob (the line-art stage; the sprout concert in Cycles,
  `studio/planet/concert.py`, driven by the same sections and sound), more line-ups and camera moves, other orders
  (bass first), other questions. Dylan's own bounces from the Ableton projects would beat any separation.
- **pick a side** is rebuilt ([[styles]] `sides`): one engine, a picture a page. Next on the same engine, so that pages
  do not all run one script (Dylan, 2026-12-16: "variations of this type of content ... as many as possible without
  being suspicious"): **freeze** (one crowd, moves only while the drums play; the drums drop out without warning; the
  one who moved is pointed out), **which half is the bass** (two unlabelled halves, the answer in the last bar),
  **count the switches** (the parts trade at uneven lengths; the count is the caption's last row), **find the one on
  the wrong side** (one member of the left half moves with the right's part). Each is a new section plan and script
  over the same sound and skins. Also: `pair` (drums against the voice), a third script, per-skin scripts.
- **build the song**: the crowd starts still; each stem that enters wakes one more block of it.
- ascii.terminal.dreams has a trial lane with nothing in it: its next new look (more fly-through scenes) goes there.
- **marble** (physics.bounce.lab): Dylan, 2026-12-15: "not on par... the reference was WAY better". The file sent as its
  reference was the illusion reel; ask for the marble reel itself and measure it before touching the renderer.

## Formats to build next, from the 2026-12-14 audit ([[reviews/2026-12-14]])
The rule the numbers keep showing: a page jumps when its format asks or resolves something in the first seconds.
In order of expected return:
1. **digital.petri.dish**: new disturbances for the sand dish (a stamp pressed in, a crater a beat from dropped balls, a
   four-tine claw dragged across), and a sand pendulum that draws on the dish. The scoop in sand is the network's best
   cell (12,603 median); every variant of it has cleared 2,200.
2. **physics.bounce.lab**: the marble board is the right mechanic but plain. Get the reel it copies and measure it the way
   the illusion's was ([[traps]]); likely real rolling marbles (a small C or pymunk solver) and a lit board.
3. **earth.data.live** (flat at ~180 with one post in ten over 1,000): "guess the city" (the flights round an unnamed hub,
   the name on the last bar), one aircraft's whole day, the night side as a quiz. Its one proven lever is a question on frame 0.
4. **fourier.reveal**: things and animals as well as countries ("what are the circles drawing?"): the illusion page's 21
   shapes and the gallop rig's outlines are already in the repo.
5. **rotation.illusions**, kind motion: real locomotion plates (Muybridge, public domain; an Actions job can fetch them, a
   cloud session cannot) in place of the rig; a bird, a fish, a word that can only be read while it moves.
6. **ascii.terminal.dreams / ascii.cinema.tty**: more fly-through code scenes like tunnel (1,767) and saturn (1,417): a
   canyon, a ring station, a wormhole.
7. **psychedelic.station** (nothing over 190 in three weeks): the motion after-effect ("stare 15 s, then look at your
   hand"), and marbling if it works on the dish.
8. **what.if.town / dylancantor23**: the planet format's interiors (the igloo room, everyone round a fire) and a low-poly
   Dylan living there; dylancantor23 is the one page allowed to show him.
9. **The pages with no numbers** cannot be tuned until their tokens carry the insights scope ([[traps]]).
- **Picture sort race** (algorithm.races; screenshots Dylan sent 2026-12-15 of @verycoolmango "CAN BOGO SORT WIN?", 70k
  likes): a public-domain painting cut into 65,536 pixels and shuffled; two panels, each a different sort putting it
  back (quick sort against bogo sort, with a shuffle counter and a line of commentary that changes). We only have
  stills: get the reel itself and measure its pacing before building (`traps.md`). Paintings: the museum_zoom library.
  It would be a new `topic` for `race_video.py`; sorts as bars sit at 213 a post against paths' 1,431, so a sort
  needs this kind of picture to earn its place.
- 2026-12-17 (Dylan's reference): a "follow the pink bubble" tracking game: clay-style 3D faces, one blows a bubble, they shuffle, "who's got it?" with a numbered grid, reveal. Fits a play-along account (tests8 / illusions); our own characters, Blender.
- retro `familiar`: more places (mall atrium, cul-de-sac at dusk, boardwalk, empty arcade, CRT bedroom), better characters and backgrounds, more animation (Dylan 2026-12-17).

## Birth flowers still to draw (2026-12-22)
The Almanac's list (almanac.com, birth-month-flowers-and-their-meanings): April daisy or sweet pea; May lily of the valley or hawthorn; June rose or honeysuckle;
July larkspur or water lily; August poppy or gladiolus; September aster or morning glory; October marigold or cosmos; November chrysanthemum. The engine is
studio/coverviz/bloom.py. Post each month's in the two weeks before the month begins.
- retro `carts`, the sequel to `lane` (2026-12-23): **ONE MORE LANE 2: PARKING**. Same city, seen the morning after. The 48 lanes are empty, the one resident has a car, and the button now says "add parking". Every lot needs a road to it, every road needs a lot; the last lot goes where his house is. "Parking: 11,000. People: 0. Still no spaces near the entrance."

## Dylan's references, 2026-12-27 (looked at frame by frame)

- **A box that closes** (@visualanimationss DhSynEbIhH3, 101K likes in 4 days, 29 s): two arms fold shut round one ball, every close makes more
  (1, 9, 21, 45, 85, 287, 633, 1,251), the limit stands under the count from frame 0 ("max 1,999"), the ring glows orange at 1,999 and bursts at 2,000.
  For physics.bounce.lab, beside `burst`: the limit on screen from the start is what ours lacks. Our own mechanism, a close a bar, the burst on the drop.
- **A song drawn by equations** (@graph.beats DhZiC1zBlZK, 18K likes, 44 s): one part at a time on a polar graph with its formula (1/6 .. 5/6), then all together (6/6).
  For our own songs with their stems: tiny.code.loops or fourier.reveal.
- **One flight through toy worlds** (@nortprodctns DhVC-OZhQmA, 542 likes, 19 s): city, rainbow road, tiny planets, slot machines, clockwork, a whale, clouds, back to the city. Look for retro.vibes.arcade; costly.
- **Inside the track** (@dunchyk, a techno producer, 27.5K followers; his two pinned ones have 2M and 1M views, his others mostly hundreds to a few thousand). 24 s: a claim about the
  viewer's own body ("your head drops on the kick, this sound lifts it back"), one line drawing that moves with that part, the part alone, without it, all of it, a question, the next one.
  Our nearest is `breakdown` (dylancantor23, its best style). For a band page or sonic.dancer, on our own stems.
- **Step inside a painting** (Dylan: "I think that series could do well"): `walkin`, PR #710. The next painting needs its own measured scene.
