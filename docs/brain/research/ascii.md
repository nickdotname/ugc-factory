# ASCII video: what makes the good ones look good (2026-12-02)

For [[styles]] `ascii` (@ascii.terminal.dreams) and `cinema` (@ascii.cinema.tty). Written after watching nine
posted videos at 1 fps (contact sheets in the PR) and reading the people who do this best.

## What our posts looked like (blunt)

- **cinema**: at phone size the letters are not letters. 12 px cells over a dim wash of the film read as a murky
  halftone photo with a screen-door; dark busy sets (crowds, foliage) fill with o/0/x noise, so the figure does not
  separate. The best post (rocket launch, 213 views) was full colour with a bright subject. Since 11-26 every post is
  91-132 views, the last three 26-95; watch time ~2.5 s, 80%+ skip. The `paper` look was the most picked and is the
  learner's worst (0.92); phosphor (1.04) and crt on (1.04) are its best.
- **ascii**: the pixel worlds and the galaxy carry it (court 1,354 / 1,015, bridge 1,368 / 683, galaxy 1,831 / 802,
  hoops 963). The letter scenes are the floor: wild (a dim, red, letterboxed octopus: 137, 139, 83% skip), boulder
  (188/178/147), goldfish (205/153), jelly (144-233). Jelly in `mono` is a grey sculpture; with ember it glows.
- Raymarched scenes cost 1.8 s a frame: 1.0 s of it was two full-size Gaussian blurs for the glow.

## Sources and what each one gives us

- **Acerola, "I Tried Turning Games Into Text"** and its shader, [AcerolaFX_ASCII.fx](https://github.com/GarrettGunnell/AcerolaFX/blob/main/Shaders/AcerolaFX_ASCII.fx).
  Fill: luminance quantised to 10 levels (with exposure/attenuation = a gamma). Edges: difference of Gaussians
  (sigma 2, k 1.6, tau 1, threshold 0.005), Sobel angle on the DoG, binned into | - / \, and each 8x8 tile VOTES:
  an edge glyph only if at least 8 of its 64 pixels agree on the winning direction. Optional depth and normal edges
  (threshold 0.1). White glyphs on black by default. Lesson: an outline is a drawn line, decided per cell by a vote,
  not per pixel. On clean CG it is beautiful; on grainy 1920s film (tried here) it makes rows of dashes, so we use it
  only where the edge is a real silhouette (the raymarched scenes' rim).
- **Alex Harri, [ASCII characters are not pixels](https://alexharri.com/blog/ascii-rendering)**. Each glyph gets
  a 6-number shape vector (light in 6 staggered circles of its cell, normalised per component); each cell is sampled
  the same way and the nearest glyph wins, so an edge through a cell picks ' " ^ for its top, _ , . for its bottom,
  / \ | for slopes. Two contrast steps: directional (a lighter neighbouring sample darkens a component: sharp
  boundaries, no staircase) and global (normalise by the cell's max, raise to a power). Cache by quantising the
  vector (5 bits a component) or use a k-d tree. Lesson: this is what makes ASCII look hand-set instead of a halftone.
- **[Hermes "ASCII video" skill](https://hermes-agent.nousresearch.com/docs/user-guide/skills/bundled/creative/creative-ascii-video)**:
  adaptive tone map (1st/99.5th percentile, then gamma ~0.75), never `canvas * N` (clips), screen-blend glow, keep
  the frame's mean above ~8/255, mix grid densities per layer. We already do the percentile tone map.
- **[Emil Widlund](https://polar.sh/emilwidlund/posts/the-secrets-behind-rendering-anything-as-ascii)**: choose a
  ramp of visually distinct glyphs ordered by measured contrast in THE font used (we measure ink from the atlas).
- Braille / half-block subpixel players ([dotmatrix](https://pkg.go.dev/github.com/kevin-cantwell/dotmatrix),
  [termflix](https://docs.rs/crate/termflix/0.7.1/source/src/render/braille.rs)): 2x4 dots a cell is 8x the
  resolution, but it reads as dots, not letters; wrong for an account whose point is "every frame is text".
- TouchDesigner / After Effects ASCII looks ([alltd.org](https://alltd.org/?p=25555),
  [provideocoalition](https://www.provideocoalition.com/ascii-art-after-effects/)): the viral ones are high
  contrast (subject on black), colour per glyph, a glow, and a layout that leaves the subject big in frame.

## What concretely makes the best look better (ranked for us)

1. **Figure on a black page.** No wash behind the letters, a real black point, so a silhouette reads at arm's length.
2. **Letters chosen by shape** (Harri), with temporal hold so still parts do not shimmer.
3. **Denoise before choosing letters** (edge-keeping blur + a short running average within a shot): film grain
   otherwise becomes flickering letters.
4. **Outlines as strokes only where the edge is real** (Acerola's vote; the raymarched rim). Not on grainy film.
5. **Colour per glyph, bright, with glow** (the winners: galaxy, ember, colour launch).
6. **Bigger subject in frame** (jelly fills a third of the frame; the pixel worlds fill it).
7. Avoid misleading glyphs in fills ($ reads as money in a crowd).

## What was built (2026-12-02)

- `studio/asciiviz/glyphs.py`: shape letters (6-part vectors, directional + global contrast, hold), Acerola voted
  outlines (available, off for film).
- cinema: `glyph` knob ink | shape (1:3). Shape: bilateral denoise, half-strength CLAHE, running average in the shot,
  black point 0.2, wash 0.06, brighter letters. Look odds paper 1 / phosphor 4 / amber 2 (was 4/2/1), crt on 2:1.
- ascii: `outline` knob off | rim (1:3) for the raymarched scenes (silhouette drawn as | / - \ along the rim);
  glow blurred at quarter size (jelly 1.8 s → 0.43 s a frame); palette odds by the learner (ember up, ice down);
  wild and boulder retired (nightly.yaml and WEIGHTS), hoops 2 → 3.

## Second pass (2026-12-02)

At phone size the first pass was barely different from the old look: 12 px letters are texture whatever letter they
are. What made the visible jump: **big cells** (cinema 18 px / 60 across; ascii 14 x 26 / 77 across) with the shape
letters, so every letter is legible; for the 3D scenes six rays a letter feed the shape match, and the jellyfish comes
out in / \ | _ ' like a hand-made piece. Shot choice for one big clear subject (`subject()` in cinema_video.py).
Lessons: Harri's strong contrast steps are for clean renders; on film texture they crush mid-tones to dots (use
1.3/1.2). A hard black point loses faces; a faint wash (0.13) keeps the subject recognisable while the letters stay
the picture. numpy at six rays a letter is 0.8 s a frame, under the old 1.8 s, so studio/gl.py was not needed (the
scene code shown in the panel stays the Python that draws it).

## Third pass (2026-12-08): what the reference actually is

Dylan: "our ascii still isn't nearly on par with the references". Looked at @ascii.in.motion again (five posts, 1,700
followers; reels at 965K, 270K, 6.7K, 5.1K, 5.0K): top = a 3D scene in letters, bottom = its code, HUD with bpm / bar /
beat. We had copied the layout and missed the picture:

| | reference | ours until today |
|---|---|---|
| grid | about 120 letters across; a letter is a pixel-sized stroke | 77 x 32 (cover) / 60-77 (ascii, cinema): letters as blobs |
| picture | 3D, in perspective, lit; depth fades to black | flat 2D diagrams; film frames turned to mush |
| strokes | / \ | - follow the surface, so the lines carry the shape | brightness ramp, or stripes with no direction |
| colour | two hues and white on black; one hot highlight | many flat colours, or one dim tint |
| subject | one thing to watch (a ball, a manta), moving | small subject in a big black frame (galaxy), or none |

Built: `studio/coverviz/space.py` + scenes lighthouse, tunnel, record on a 120 x 60 grid (9 x 16 px cells); the painted
scenes moved to the same grid (Starry Night gained the most: the swirls are strokes now). Lessons: wobble on a line
field must stay well under one line spacing or the strokes turn to zig-zag; thin letters (- _) carry a third of the ink
of / and |, so flat runs read dim; lines that converge on the subject (the sea to the tower) do the composition for you.
Still short of the reference: its shading is smoother (several rays a letter) and its scenes have a moving hero object.
Next: six rays a letter for solids (the old shape letters), a comet / koi / train as the moving subject, and retire the
flat picture pieces if the 3D scenes win.

## Fourth pass (2026-12-09): the page itself

Dylan: "make sure the normal ascii account is also as optimized as possible". What @ascii.terminal.dreams posted on
12-08/09: three `ascii` videos a night that were pixel worlds (bridge, court, subway: blown-up pixels, no letters) and
two fine-grid code scenes. Its numbers (61 posts, typical 214 views): court 479, subway 554, galaxy 346, bridge 258;
every retired scene was a coarse letter picture. So the page's best subjects were not ASCII, and its ASCII was not its
best subject.

- **Tried and dropped: the voxel worlds set in type automatically** (a letter per 2 x 2 canvas pixels, chosen by
  material and face: tops `- = #`, walls `| H` and `/ %`, water `~`, leaves `& % @`, people `o # A`). The court read;
  the subway (a white-blue block, the station's lettering gone) and hoops did not. A voxel world has a detail every
  pixel; at 120 letters across that is static. A converted picture is the 12-02 lesson again ("film frames turned to
  mush"): a scene has to be designed for the letters.
- **Built: the same subject drawn for the letters.** `rally` (coverviz/rally.py): the court in perspective, the lines
  doing the composition (they all run to one point), the surface as strokes lying on it, the ball hit on the beat as
  the only yellow thing, two players who run to where it will land. `station` (coverviz/station.py): the subway from
  the platform, the train coming in along the lines, a board that counts the bars until it arrives. `saturn`: the smooth day-to-night ramp the 12-08
  scenes lacked, and a moon that passes in front of the planet, behind it and through its shadow.
- Mix: cover_ascii 3 a night, ascii 2 (it was 2 and 3). The pixel worlds stay as the measured control until the code
  scenes have numbers (their first posts go out 12-10).
- Next, in order: read the first week of cover_ascii numbers by scene; a basketball court and a bridge drawn for the
  letters if rally and station beat their pixel versions; retire the galaxy if a code scene beats 346.
- A scene file must not be named after a Python library (`platform.py` broke every import that came after it).

## Fifth pass (2026-12-10): six references from Dylan ("use all of this as improvements/inspo")

| reference | what it is | what makes it work | where it goes here |
|---|---|---|---|
| @lucentride.studio, `living-pond.js` (24 s video) | a koi pond from above in about 110 x 145 small square cells, code panel under it | a mark in **every** cell (a dash in the dark, a bigger dot the brighter, a stroke along edges) and the cell's own colour behind it, so the picture is solid and lush, not marks on black; several living things on keyed paths; small events timed to the music (a petal lands "on the phrase at 9.51 s", the light goes gold, a dragonfly comes); the comments in the code tell that story | **built**: the dot grid (`page.py` `BACKING`, `INK`, 10 px cells, 96 x 108) and `crossing` |
| @motionmadsnail, "KOI ERROR" (4.0K likes, 2.0K saves) | a typed receipt; a painted koi swims through and the type is pushed aside, piles up, turns purple | type as a material; a plain document as the world; one body disturbing it | **built** as our own: `spill` (the page is the program, a ball knocks letters loose, they fall and heap like sand) |
| @dwcminh.ascii, dragon curve | a fractal drawn in `+ - |`, rainbow along its length, unfolding, a big serif `FOLD = 10` counter; same picture + code panel layout as ours | a mathematical object that grows by a rule you can watch; one number counting up | **built** 12-10: `dragon` on the dot grid, a fold every two beats, `FOLD = n   segments 2^n` under the picture (`count()` in a scene file) |
| @dwcminh.ascii, "solitude" (2.5K likes, 1.2K saves) | side-on pixel painting: snow, three street lamps, a bus shelter, a cat under a lamp; `lamps lit 3/3  flakes 420`; one lamp stutters | mood before spectacle: warm light in cold blue, one small living thing, one flaw (the failing lamp) | next: a side-on quiet scene for the pixel worlds (they are all isometric and busy) |
| @vayrenlabs, "REVERSE THE SPIN / Level: Extreme" (6.5K likes, 1.7K shares) | the spinning-dancer illusion on a dotted ring, a title and a level | a dare in three words, a difficulty level, a figure that can be seen turning either way | **built** 12-10: rotation.illusions `ask: dare` (our own shapes; theirs are game characters: not ours to draw). The level is real: beats a turn (easy 16, hard 8, extreme 4). The shape stands on a ring of dots |
| @mindgrainss (12.9K likes, 4.3K shares, 6.0K saves) | black and white kinetic type: a small line, one huge word, a spaced line; a glowing figure among grey ones | one word carries the frame; the picture is a diagram of the sentence | **built, switched off** 12-10: `set: poster` in `studio/text_video.py` (still a still card on the page's gradient; the hierarchy only, no figures: a figure would be decoration on a one-line joke). Off because Dylan's 12-01 ask for these pages was the plain card; his call |
| "Type the password 2278 fast" template | a keypad over the picture, a code to tap | the viewer's thumbs are the content | **built** 12-10: 8bit.tests `test: code` (TYPE THE CODE: four digits lit on the beat, five from memory, eight at two a beat) |

What the dot grid changes about an old lesson. "A converted picture turns to mush" (12-02, 12-09) was true of 60 to 120
letters on black. It is not true of ten thousand small square cells with a mark and a colour in every one: at that
size the marks are a texture and the colours are the picture. So a scene for the dot grid is painted as a picture
(soft fields, discs, glows), then marked; a scene for the letter grid is drawn as lines.

## Seventh pass (2026-12-22): ranked at phone size, and one event to wait for

Every live look drawn at 360 px wide. Ranked by eye against the reference pages in the passes above (no reference page was
opened again this time), with our own median views:

1. spill (1,872), donut, horizon, burn (no numbers yet): the page or the object is destroyed while you watch. Colour, one body.
2. tunnel (1,525), saturn (1,434), station (484, best 1,704): one bold shape in depth, one or two hues.
3. crossing, starry, lighthouse, wave (405-651): full frames, but the same picture at second 1 and second 12.
4. rally, nighttrain, dragon (218-275): small or thin subject; you have to look for what moves.
5. record, earthrise (163-188), and cinema's still paintings (80-125): nothing changes.

What separates 1 from 5 is not the letters: it is that frame 300 looks nothing like frame 0. Mean difference between frame 0
and frames 120 / 300 at phone size: spill 36, horizon 38, burn 38, donut 32, against saturn 4, nighttrain 4, record 7.
(saturn and tunnel show it is not the only way.) What separated the whole set from the references was brightness: see
traps.md, "A letter picture that looks dark on a phone".

Glyph choice was already shape-matched (six samples a cell, two contrast steps; https://alexharri.com/blog/ascii-rendering), so
that was left alone. Built: cube, glass, launch, unsort, bytes ([[styles]]).

## Ideas not built

- Shape letters in the typesetter (letters.py, goldfish): needs per-family shape vectors.
- Openers (another agent owns the `opener` knob): for cinema, open on the clearest silhouette frame with the title,
  not on a busy wide shot (The Cameraman sample opens on clutter).
