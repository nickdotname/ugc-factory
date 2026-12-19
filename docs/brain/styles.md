# Styles (renderers)

Back to [[README]]. A style is one script in `studio/` that turns `(song dir, seed, window)` into a finished
vertical video with the song as its sound. `studio/nightly.py` maps styles to scripts (`VISUAL` = picture styles
that can use any stretch of a song; `LYRIC` = styles that show the proven lyrics, so only well-timed stretches).
Every random choice inside a renderer goes through `studio/knobs.py` (`K.pick(name, options, rng)`), which records
it so [[learning]] can score it; `CQ_KNOBS` forces knobs.

**Openers (`opener` knob, 2026-12-02, `studio/opener.py`, [[research/openers]]).** Every active picture style has two or
three first-second openers of its own against `none` (the control), drawn over the video (nothing is delayed), moving by
frame 1 and gone by 1.2 s: tinycode `peek`/`fast` (native), physics/fluid/alife/reveal `typed`/`punch` (the scene's run
command), stopit `count`/`punch`, earth `typed`/`ticker` (the real source; the real count), glitch `progress`/`typed`,
nyc `rec`/`punch`, cinema `print`/`typed`, race `typed`/`punch`, tests8 `hit`/`punch`, toon/type/rocket `hit`/`punch`, satisfy `punch`/`sweep`,
psy `hit`/`sweep` (not under fact-reel cards), zoom `punch`/`sweep`. Not yet: ascii, illusion/stare/hue, lowpoly/town
(ideas in the research note), the band styles (their frame 0 is a face, hook.py is their opener) and never the text
pages (static cards). Force one with `CQ_KNOBS='{"opener":"typed"}'`; draw one over any finished video with
`python studio/opener.py demo IN.mp4 STYLE KIND OUT.mp4 [k=v ...]`.

**Song credit (`credit` knob, 2026-12-07, `studio/credit.py`).** The posts go out as each account's own "original audio"
(no tappable song), so the screen is where a viewer finds the song. Audit before the change: every active picture style
already drew a small credit ('♪ song — close quarters', lower case, 26-36 px: angle, depth, ebru, hue, measure, stare,
turing, reveal at 26 px, mostly 60-70% grey; turing/depth/angle at y 1590-1650, under Instagram's caption overlay); nyc
drew none; the text pages none by design. Now every Video-class picture renderer plus psy and the ascii/pixel engines pick `credit` on their own dice:
`persistent` (the small line, as before: the control), `end` (no small line; a bold one-line card '♪ Song Title · Close
Quarters', in the song's real case on a dark pill, for the last 2.4 s, at most 40% of a loop), `both` (the small line,
which the card replaces at the end), `none` (2:2:2:1). **The card takes the small credit's own place** (`credit.LOOK`:
that credit's y and alignment), so it never lands on a style's HUD, counters or labels, which were laid out around the
credit line; checked on an end frame of every style that renders locally (2026-12-07: tinycode under its status line,
the illusion wheel under '214 turns a minute', physics under 'escaped / after N bounces', alife under its two HUD lines,
fluid between its labels and the equations, ebru under 'drops N'). stopit keeps a two-line card in the empty road; ascii
and pixel worlds put it in the top label row, and ascii's code layout gets none (`persistent | none`). The card fades out
over the last 9 frames, so loops stay seamless. Renderers draw `self.credit` each frame and `credit.attach` blanks it on
frames it should not show. Not wired (`CARDLESS`, no knob): type and the math engine (math, race, tests8), whose
credit is drawn inline on a page full of type; the text pages (never); the band styles (band, producer, lofi, cursor,
cutout, mv: the band's own accounts). Not checked on a frame (footage or data not in a cloud session): glitch, cinema,
rocket, retro, toon, zoom, vintage, nyc, earth; they use their own credit's spot. `CQ_KNOBS='{"credit":"end"}'`
forces one.

| style | script | account | what it is | knobs (as of 2026-11-23) |
|---|---|---|---|---|
| band | lyric_video.py | close__quarters | Y2K desktop lyric video with band photos and, on most videos (75% when left to chance), Dylan and Nick reacting line by line. Opening line flashed for 2 s (`studio/hook.py`): relatable / curious / plain / **statement** (hot takes said, not asked; half of videos open on one). The 'debate' and 'comment' angles ("change my mind", "agree?", "which line hit hardest?") were removed 2026-11-24 as engagement bait (also the weakest angle: median 67 views, n=8). Held lines dropped (they sat under Instagram's caption). Title under the top 250 px | wall, chrome, theme, caption, pictures, punch, chroma, scan (+ hook angle, faces) |
| lofi | lofi_video.py | close__quarters | the band's own dance footage cut out, in a Y2K media player, the sung line as a subtitle under it; frame 0 is a dancer, face to the camera. Retired 2026-11-26 on n=2 (median 48); back at one a night 2026-11-28: by then n=8, median 117 views, 8 of the account's automated shares+saves, and the two hand-made dance posts that are the account's best reels (350 views/21 shares, 171) are this format. Records the dance it showed (`segments`: clip, song t0, t1) and, given the account's record (`CQ_USED`, studio/used.py), moves a stretch that is mostly already-shown dance to the same song's least-shown stretch of the same length (prefers, never refuses) | chrome, wall, theme, pop, tint, pace |
| cursor | cursor_video.py | close__quarters | the band rebuilt out of mouse cursors in a 3D Win98 world. One a night since 2026-11-28 (n=7 settled, median 135 views but 2 shares+saves); the stairs world (the figure small at the top of a stack of title bars, 50 and 52 views) is retired in nightly.yaml and a mix never opens on it | world, glow, cursor, drift |
| cutout | cutout_video.py | close__quarters | the dance footage cut out full screen with sticker outlines, thrown around on the beat (big, echo, grid, duo); behind them flat colour with rings or library footage graded to the palette; spring motion, squash on the kick, a slide in each bar of a third of the width (not the first: frame 0 is the cover; a full-width slide emptied the frame every bar). Since 2026-11-28 frame 0 is a face: the stretch moves by up to a bar (whole beats) to where the cut-out faces the camera (`facing`: skin share of the head, no face model), the first bar is never `grid` and shows the person facing the camera; two of the first three posts opened on a back or an empty edge. Opening line for 2.6 s (`hook`: "the band, dancing to the band", "new album. old moves." ... or none; "living room" lines only on indoor footage), true of every video, no asks, drawn over the chest (y 0.56) and the sung words at y 0.6, not over the eyes. Credit 40 px above Instagram's caption area. One a night since 2026-11-28 (7 until 11-26, 2 until 11-28; first posts 109 and 62 views, 0 shares). Records `segments` and prefers unseen dance like lofi. Since 2026-11-27 nightly also offers it the `short` cut (a 6-9 s loop from the stretch's strongest line, `knob:cut`, short-leaning prior): rendered with no words (`CQ_LYRICS=none`; the hook line still opens it) and its last 9 frames fading into frame 0 (`CQ_LOOP=1`, `lofi_video.looped`), so a replay has no seam; lofi gets the same. cq_band's `join` is capped at 20 s | stage, palette, trip, outline, words, bg, tone, hook |
| mv | mv_video.py | close__quarters, dylancantor23 | the band's own posted music video (studio/mv/index.json, `studio/mv_lib.py`; first: the Paris montage to Won't Be the Same Again, laid on its side in the reel and turned back upright here, never shown sideways), a stretch of it played over the clean master with the words: `fit` the landscape video across the middle over a blurred copy of itself, or `square` a 960 px crop; `line` karaoke under the picture or one big `word` at a time; opening line for 2.6 s (`hook`: generic lines plus the clip's own in index.json, or none); credit above Instagram's caption area. Only stretches inside a clip's usable picture (nightly: `mv_lib.cover` = 1; the renderer moves a window that is not, or exits 3). Trial reels (the clip is `trial`). Takes part in studio/used.py (footage key `mv:<clip id>`, segments in song seconds): a window an account has already shown moves to the nearest unseen stretch, or exits 3. ~45 s to render 14 s. Since 2026-11-28 | frame, words, grade, punch, hook |
| producer | lyric_video.py | dylancantor23 | a DAW with the song's four stems (vocal, drums, bass, instruments) as tracks; the SOUND is rebuilt from the stems to match: **build** = one part alone ("VOCAL ONLY" / "DRUMS ONLY"), the others unmuting one per bar, then the master ("FULL MIX", punch-in, a bigger reaction); **strip** = full mix, one part alone for two bars, then all back in. Muted tracks are grey with a lit M, the soloed one a lit S, a part coming in flashes. Frame 0 carries a line that says what this video does (`STORY_LINES`, computed seconds only); lyrics only while the vocal plays, below the top 250 px. The old scrolling-waveform view (`scroll`: lanes/mixer) is off the menu since 2026-11-24 (median 22 views); `CQ_STORY=scroll` still draws it. Since 2026-11-28 every producer video has the producer on screen from frame 0, listening, over the right of the lanes (500 px), then reacting bigger at the drop: the three posted producer videos with no face did 1, 7 and 16 views, the ones with a face over the lanes from the start 124-161 | story, first, colours, punch, caption (+ faces, hook none) 2026-11-29: `join: 14`, `cut: full` retired (windows under 12 s: median 119 views against 36-58). |
| type | type_video.py | the.loose.change | kinetic type lyrics as a two-ink print: each line is on the page from its start as empty outlines, and every word is inked the moment it is sung (so frame 0 is always a readable lyric, never a title card); rows justified to the full width (a poster block); a giant cropped echo of the line's biggest word behind (outline or halftone); a typeset header (EDUCATION nn/15, the song's clock) and credit; everything inside Instagram's safe area (x 96–924, y 290–1470); the spot ink sits out of register and jumps on the snare, the page leans in on the kick. Lines under line_conf 0.5 ink all at once; words past the vocal stem's end are dropped; gaps over 1.6 s split a line. Rebuilt 2026-11-24 (stack and split retired; slam down-weighted, its giant word is often 'and') | layout (block, slam, scroll), palette (riso, kraft, night, mint, news, hazard), font (fraunces, anton, figtree, montserrat), motion (wipe, pop, block), texture (riso, photocopy, clean), echo, flip |
| psy | psy_video.py | psychedelic.station | audio-reactive fields (kaleido, tunnel, marble, oil, julia, moire, warp, voronoi, spiral) or a Bryce-style ray-traced world; every real drum hit punches the picture in and splits its colours; no lyric word or line in frame 0 (it is the cover); hook box below the top 250 px; with `CQ_CARDS` it is the fact-reel background (no line figures through the cards). rings and cells were dropped 2026-11-24. **The fact reels carry the account** (2026-11-28: 7 of 9 got a test batch since 11-26, median 139 views, 4-8 s watched; the visualisers 3 of 8, median ~45). `studio/post_factreel.py` makes them from `studio/carousels/` specs: posted carousels first, then specs that never became carousels (the carousel job is off), part 1s before part 2s, part 2s in the order their part 1 did best; `DRUGS` keeps the LSD/psilocybin stories off (a policy precaution: huxley got 186 views and 16 shares, leary-escape 129, so the numbers did not show a penalty). **Satisfying fields, 2026-12-02** (`studio/psy_satisfy.py`, [[research/satisfying-artsy]]; the visualisers are 75-90% skipped): `mandala` (~24,000 points scattered over frame 0 snap in ring by ring, one ring a beat, into a sym-fold rosette that breathes on the kick, then fly back to their frame-0 places in the last 0.45 s: a seamless loop) and `pour` (paint drops land in the middle on the beats and push the older paint into rings with the exact marbling map, 3 down on frame 0, then two sym-tine strokes pull the bullseye into a sym-petal flower). The field is drawn on the old dice, then 3 seeds in 10 on their own dice become one of the two (nightly's forced field wins); with them no motif, ring, strobe, lyrics, second field or feedback, and those knobs are dropped from the record; sym 3 is drawn as 6. Captions captions/psy-mandala.txt, psy-pour.txt (`field` is a BANK_KNOB since 2026-12-02); keywords psy-mandala, psy-pour | field, pal, sym, motif, feedback, mirror, lyrics, trip (bryce in acid colours that turn on the drums), ... | **2026-12-08, field `portal`** (studio/psy_portal.py; half the visualiser seeds, never under fact cards): hard-edged scalloped rings in six flat colours at full size streaming out of one centre, shaded like cut steps, colours stepping on drum hits; knob `subject` walker (a figure from behind, a step a beat) or none; no hook banner, star, ring or lyrics. After the posts that lead "psychedelic visuals" on Instagram.
| collage | collage_video.py | psychedelic.station | mirrored techno-temple collage | palette, density, ground |
| liminal | liminal_video.py | nostalgia.hub.vhs | childhood places on a family camcorder tape, ray-cast in code (no footage, logos or characters): **playplace** (ball pit, padded walls, nets, tube slide), **rink** (the neon cosmic carpet, mirror-ball spots on the drums), **lab** (school computer lab after hours, CRTs with drawn desktops / starfield), mall, backrooms. **Retired rooms cannot be drawn** (`RETIRED`: office, parking, pool, school, hotel; off the menu, so not even nightly's one-in-ten free video gets them; a fact reel may still set its story in one via `CQ_PLACE`, behind its cards). **Something is wrong by second 1** (2026-11-27, reviews/2026-11-26/archive.md 2): the line from frame 0 is second person, present tense and true of the clip (`LINES`: "you're the last kid in the play place. the lights go out", "...every screen goes black" in the lab), and on a drum hit in frames 9-27 (else 15) the whole room goes dark for 0.4 s and the tubes stutter back (`BLACKOUT`, `OUT`; none under fact-reel cards). Every tape carries its line (nightly's `opening line: without` is not honoured). **As a fact-reel background** (`CQ_CARDS`, `CQ_PLACE` from the spec) the lab keeps its overheads on (2026-11-28): after hours it was a grey-black corridor behind the card, and the 7 lab reels got 3-60 views (1 test batch) against 6 of 6 in the lit rooms (Chuck E. Cheese 244, Pokémon 241, Game Boy 224...); the obituary-date headlines (AIM, LimeWire, Club Penguin, dial-up) were all lab reels too, so the two causes are confounded. Step bob, tilt and tracking tears on the big drum hits, all looping with no seam. `CQ_FULL=1` saves full-size frames | place, tape, tint, label, stamp, pace **0 a night since 2026-11-29** (17 tapes since 11-25, no test batch); nostalgia posts fact reels only. |
| dream | dream_video.py (places: studio/dream/scenes.py) | nostalgia.hub.vhs | **2026-12-08.** A liminal place built from primitives and rendered once in Blender (Cycles, CPU; bpy 4.x on the runner, checked on 4.5 and 5.3): `doorway` (a lit doorway standing in a shallow sea at dusk), `hill` (a door on a green hill, blue sky, clouds), `pool` (a tiled pool hall, daylight at the far end). The still is 15% larger than the screen and comes with a second picture (red = distance, green = water); dream_video.py pushes in slowly (near things slide a little more), shimmers the water, lets the bright thing glow on the kick, adds fine grain. One line over the sky in a soft serif (knob `words`: line 3 in 4, none 1 in 4; `LINES` in dream_video.py: "do you remember this from a dream?", a scene's own lines half the time; said to one person, never an ask). Knob `scene`. One still costs minutes of CPU (pool the most), so 1 a night. After the posts that lead "liminal spaces" on Instagram: bright, clean, one object in a vast empty place. |
| math | math_video.py (+ studio/mathviz/) | math.explainers | integrals, Fourier, derivative, zeta, paper fold, sci8 pixel science (brain, heart, eyes, fission). Since 2026-11-27: the song credit sits in the top band at (40, 268) (every scene's bottom band is full of its own type; at y 1885 it was under the caption), the integral/derivative headers and chips sit under it even zoomed in, and the first title line is at full alpha on frame 0 (the cover). Topic weights fourier 3 / zeta 3 / fold 2 / sci8 1 / integral 1 / derivative 0; sci8 subjects brain 2 / fission 1 / eyes 1 / heart 0. **`beats` knob (2026-11-27): 44 or 24, 24 twice as often.** The 44-beat scenes run 17-51 s and the sub-20 s posts scored best, and nightly never cuts a WHOLE style, so the length is the renderer's own knob: at 24 beats (six bars, 8-14 s) every scene keeps its question on frame 0 and reaches its resolve by the end, and `kit.render` fades the last 9 frames into frame 0 so it loops. zeta: a zero every beat (14 in beats 4-17), the formula and Riemann's question from 11, the prize at 18. fourier: 8 harmonics one a beat, the square at 12, the fold back from 18. fold: the first 4 folds one a beat, the middle 34 over beats 7-16 (every one still a true doubling), the last 4 one a beat, the answer from 20.5. integral: 4 rectangles one a beat, then doubling every beat (the chip says so), the melt at 16, the integral written once and 20/3 counted up, the words at 20.5; the antiderivative steps (beats 28-40 of the 44) are left out, since the question is what an integral IS. sci8: a six-bar cut of each chain (`SHORT_PARTS`): the hook number and the one payoff true of it alone (brain: 86 billion, 7,000 links each, 100 trillion; fission: the question, the split, the chain, the coal). derivative (retired) has no 24-beat version; a topic without one renders 44 and the knob is dropped from its record (`knobs.drop`). The 44-beat cues are unchanged. Sheets at 180 bpm (recess-rewind) and 105 bpm (notta-problem) read at phone size. **Review 2026-11-29 (math must be right):** words go inside y 250-1500 and 780 px wide (`kit.SAFE_*`, `kit.say()` shrinks a line to fit; chips under the credit at y 352). integral opens on "how do you measure the area of a curved shape?" over the shape (on screen from frame 0); the rectangles are left endpoints, so the sum reads i=0..n-1, and under them run the area and the error (computed: it quarters with each doubling); the count-up shows a plain number until it reaches 20/3 (it used to read "= 20/3 ≈ 6.044"); in the 24-beat cut the first four rectangles are drawn again (their timing was hard-coded to the 44-beat beat 12). zeta shows the series that converges on the critical line (the alternating one; Σ1/nˢ diverges there), "at least 2/3" (Alpöge-Furman, arXiv 2608.13637: a lower bound, never "67%"), the whole spiral dim behind the frame-0 question. fourier ends on "that square was 41 sine waves added up". fold's boxes sit below the top bar. Captions: one topic-neutral bank, no #calculus | topic, beats, theme, font, grid, shake, glow, chip; fold: target, room; sci8: subject, sky |
| glitch | glitch_video.py | glitch.archive.exe | **NASA's footage and our own, clean shots with a datamosh on the cut** (2026-11-27, reviews/2026-11-26/archive.md 3). Sources (knob `source`, only those with enough clips on the machine): `space` (footage theme space, NASA/Commons; `SKIP_TITLE` / `SKIP_ASSET` drop talking heads, captioned explainers, the Artemis crew names), `rocket` (our Rocket League library, studio/rocket_lib.py; each shot placed so the clip's biggest moment lands 60% in), `nyc` (Nick's own clips only: footage theme nyc with source own, minus places.json skips). Never the archive/silent films, never the band. Clips are surveyed once (`<asset>.glitch.json` in the footage cache) and cut on bar lines, **no shot under 2 s and the first at least 3 s** (`MIN_SHOT`, `FIRST_SHOT`) so a launch leaves the pad before the cut. **What the opener is is written at the top for 2 s** (`NAMES`: "Antares launch, NASA", "Earth seen by Galileo, 1990", "Rocket League, our clip", a places.json label; Montserrat 56 px, x 96-924, y ~264-400); the `rec` chrome (timecode, SRC name, KEYFRAMES DROPPED) follows it. **`mode`**: `transition` (3:1) plays the footage clean and melts each cut for 0.5 s (`TRANSITION`, back on a nearby beat; the accent only on the melt; no main, no bloom), `bed` is the old look (every cut a melt until the next beat, mains mosh / track / sort / slit / points, blooms). The melt drags the last clean frame block by block (16 px macroblocks) along the new clip's motion. Tones natural first, duotone never unless forced (nightly retires it with accent rgb and main track). **Never the same footage twice on the account** (2026-11-28, `studio/used.py`): shots come only from stretches `CQ_USED` says are unseen, the video's json records `segments` [key, start, end] in seconds of the source file (index `start` added), and with nothing unseen to open on it exits 3 | source, mode, main (bed), opener (bed), accent, tone, pace, label | **2026-12-08, mode `full` (4 in 5):** 0.7 s of the plain shot, then no key frame comes back: each frame is a P-frame on whatever is on screen (block motion + the clip's residual, intra blocks where prediction fails, blooms on kicks), saturation up, no title, no REC, no opener overlay. After @pixelord.eth (39.4M / 26.3M / 3.3M views). `transition` 1 in 5; `bed` only forced (band).
| ascii | ascii_video.py (+ studio/asciiviz/, studio/pixelviz/) | ascii.terminal.dreams | pictures set in bold letters (108 x 66, 10 x 18 px each) with the code that draws them underneath. **wild** (the most-picked scene): a real picture set in type by `asciiviz/letters.py`: each letter cell is a material (orange takes o O 0 Q, water ~ = S, leaves v V Y W...), heavier where brighter, a stroke / \| - where an outline crosses it, over a dim wash of the picture's colour; pictures are hand-picked public-domain clips with one bold subject (NASA Earth, sunrise, zinnias, a lit creek: `SUBJECTS` in `wild.py`) and, once Kaggle has made them, our own single-subject clips (koi, jellyfish, macaw...: `studio/retro/prompts.json` `subjects`, themes `subject-*`, a third of each retro run). The koi (goldfish) also goes through the typesetter; galaxy, aurora, daisies paint per cell; planet, boulder, jelly are raymarched. About a third are isometric pixel worlds (old bridge, tennis court, blacktop basketball, subway platform; since 2026-11-29 each seed builds its own: court surface clay/grass/hard/indoor and rally baseline/crosscourt/volley/doubles, hoops paint and wall, subway band and train stripe, bridge season and roofs, plus the camera's corner (never on the subway's lettering) and zoom, all recorded in `plan.looks`, not knobs; captions come from captions/ascii-<scene>.txt for these and captions/ascii.txt for the letter scenes) under a painted sky (`pixelviz/sky.py`: night, dusk or dawn, drifting clouds, distant ridges, a moon or sun, birds) with weather (rain with splashes and lightning on the big bar line, snow that settles), small worlds drawn 5x instead of 4x. fireworks retired 2026-11-24. **Menu, 2026-11-28** (27 posts): court 5, bridge 4, subway 4, galaxy 4, wild 2, hoops 2, goldfish/boulder/jelly 1, aurora/daisies/planet 0 (retired in nightly.yaml too); the winners are a thing that builds or arrives over 10-20 s, so nightly retires the 6-9 s `cut: short` here (bridge at 6.9 s: 171 views, 0 saves; the same world at 15 s: 560, 8)  **2026-12-02** ([[research/ascii]]): wild and boulder retired (floor: 137-188 views); `outline` knob off/rim (1:3): the raymarched scenes draw their silhouette as | / - \ strokes along the rim (Acerola's depth edge); glow blurred at quarter size (jelly 1.8 → 0.43 s a frame); palette odds from the learner (ember 3, ice 1, mono retired: the grey statue); hoops weight 3. `cell` knob small/big (1:3, raymarched scenes): big = 14 x 26 letters (77 x 43) chosen by shape from six rays a letter (`art_shape`, glyphs.py), so the jellyfish is drawn in / \ | _ ' like hand-made ASCII; ~0.8 s a frame on 2 cores (numpy; the old path was 1.8 s) | scene, subject, palette, ramp, layout, sparks, outline, cell, pixel_sky, pixel_weather, pixel_cuts |
| physics | physics_video.py (captions: campaigns/physics_sims/captions/physics.txt) | physics.bounce.lab | a ball under gravity where every collision is a hit from the song's Ableton project: each flight is a parabola solved backwards so it touches the wall in the frame the hit is heard (median ~6 ms from the drum-stem attack), picking of all reachable wall points the launch nearest a true mirror bounce. Three scenes, each with a question in frame 0: **rings** ("will it escape?": 3-7 rotating rings, each gap turning so the ball reaches it on a strong hit; the ring shatters with a shake and shock ring; the last escape ~0.9 s before the end, then "escaped after N bounces") and **circle** (`rule`: grow "will it fill the circle?" with "ball N.N× its first size"; lines; multiply "how many balls by the last hit?" 1→32). Every number on screen is counted from the sim; text inside x 96-930, y 260-1500. Retired 2026-11-24/26: square, pendulum (also retired in nightly.yaml); hook `hits` replaced by `ask`  **escape** (2026-11-29, after @ring_escape0's viral 1,500-ring video): 1,000/1,250/1,500 hair-thin gold rings fill the frame like vinyl grooves (one numpy field: ring index, colour and death frame per pixel are precomputed; each ring's pixels are kept sorted by angle so its turning gap is one searchsorted range; ~35 ms a frame before polish), "N rings. can it escape them all?" in frame 0, the rings left big in the middle (see-through, the ball drawn over it). Escapes land on hits (every 4th early, then 3rd, 2nd, every hit); every ring the ball then crosses breaks where it goes through (its gap is put there), into sparks and streaks, the black eating outward in ragged radial bites, all gone by the next hit; the wall ring is lit. The walls follow R(t) ~ t^2.4-2.8 up to 470 px, so a few rings an escape early and 15-40 a beat late; the last escape (strongest hit 0.6-1.6 s before the end) sends the ball out through the ~800 left, the counter at 0 before the video ends. **Audio**: the scene's song is low-passed (two biquads, 24 dB/oct, block-wise with a smoothed cutoff) from ~300 Hz to full range on a log scale with the share of rings broken, 3 dB quieter at the start, dry from the last escape (`sweep_lowpass`, `escape_audio`; the same stretch and fades as `beat.audio_clip`, so the Reel's sound and its `audio_name` credit are unchanged). talk 23-38 s: spectral centroid 221 Hz (0.5-3 s) → 395 (6-9 s) → 896 (9-12 s) → 2,125 (12-14 s) → 2,417 after the last escape (dry: 2,411). **`eq` knob (progress | burst, 1:1, own dice)**: progress is the sweep above; burst (Dylan, 2026-11-29) keeps the song shut at ~350 Hz while the ball bounces inside a ring and opens it only while it breaks through: from each escape hit until it lands on the next wall, consecutive escapes merged (and closed spells under 0.35 s), each run held open ≥ 0.5 s, opening over 0.12 s and closing over 0.25 s, open from the last escape to the end (`escape_runs`, `burst_curve`, same `sweep_lowpass`). talk 23-38 s burst, 0.25 s centroids: ~130-370 Hz shut, 2.7-3.8 kHz in each run (1.95, 3.43, 4.90, 6.38, 7.37, 8.35, 9.33 s), open from 10.3 s. Look (plan.looks, not knobs): ring palette gold 4 / silver 2 / rose 1 / teal 1, groove weight hair/fine/bold, count 1,000/1,250/1,500; `CQ_LOOKS='{"ring_palette":"teal"}'` forces one for review. Captions: captions/physics-escape.txt (BANK_KNOBS scene). **`mode` knob (classic | zoom, 1:1, own dice drawn without touching the others, so classic seeds come out as before; 2026-11-29, Dylan: "some should be going through way more rings at a time and it all zooms out when it does"; research in [[research/ring-escape]])**: zoom has 3,000/5,000/7,500/10,000 rings 1.8-2.8 px apart at the start, fixed in world units, and a camera that keeps the ball's wall 250-300 px across once it is that big and only moves while the ball breaks out (a bounce is still the classic parabola on screen; the ball stays 9 px). On 2-3 of the strongest hits between 25% and 88% of the way (1.5 s apart, chained over the next hit or two within 0.8 s) the ball **smashes**: a shockwave from the gap breaks every ring to the next wall in ≤0.24 s, tens early and hundreds late, while the camera holds the front 12% past its place and settles (punch) with a 7 px shake; a "−347" count pops beside the ball. Ordinary escapes break what the ball crosses while the camera eases back. The wall before the last escape is ~1/4 of the way out (the record's edge stays off screen until then); the last escape is a 0.5 s shockwave through the other ~75% while the camera pulls back until the whole record is 420 px across (12 px shake), count 0 ~0.25 s before the end. The field is drawn per frame as a radial profile (8 sub-samples per pixel, the rings' sheen mip-mapped, lines fading into their average as their spacing on screen closes from 2.4 to 0.9 px: no moire at ten rings a pixel; `ring_profile`, `ring_mips`) times a polar mask (1,120 radii x 1,536 angles: breaks, gaps with 1 px soft edges; `zoom_mask`), remapped to the frame; the gaps of the rings ahead line up into a shaft where the ball will go. ~0.2 s a frame with polish (15 s: ~3.5 min on 2 cores). Recorded in plan.looks: spacing, smashes, zoom_out (talk 23-38 seed 5: 5,000 rings, 5 smash escapes of 27-367 rings, the last 3,842, 30x pull-back). Both EQs work unchanged (a chained smash is one long burst run). hook and palette are dropped from the record (always asks, always gold) | scene (rings, circle, escape), rule, hits, palette, trail, hook (ask, song, none), eq, mode (classic, zoom) |
| earth | earth_video.py (data: studio/earthdata.py) | earth.data.live | real satellites (CelesTrak + SGP4), airliners (ADSB.lol) and M2.5+ earthquakes (USGS, last 30 days) on the beat, on a globe lit by the real sun. Layout (2026-11-24): globe 910 px across centred at y 862; the opening line stays on screen the whole video at y 290-420; the count, the clock, the snare's highlight, the credit and the source sit at y 1300-1500, all left of the right-hand 150 px (centred at x 495). Every word on screen is true of that video's data: no "right now" (posts go out hours later), flights say TRACKED (ADSB.lol hears some, not all), quakes say M2.5+ (USGS is complete worldwide only from M4.5). Flights: the camera dives on the busiest sky and each plane becomes an arrowhead on its own heading; no screen-space streaks while the camera moves. The dive (flights, iss) takes 70% of the video but at most 4.5 s (2026-11-28: the 1,113-view post was a 7.7 s cut closing in by 1 s; the same data at 22 s (128) and a 12 s cut (146) held a still globe for 3-5 s). Quakes open on the side of the planet with most quakes. Snare highlights are drawn in the label's colour. Palette menu: paper x2 (the most-watched posts so far), night, blueprint, ember, and marble x2 once NASA's Blue Marble / Black Marble maps (map_day.jpg / map_night.jpg, fetched once by earthdata.py into the earth-data release) are there: the real day side and the city lights on the night side. Since 2026-11-27: scene weights flights 4 / quakes 2 / satellites 1, hook question x2 (it made the 1112-view post), palette paper x2 / night / ember x2 (blueprint dropped). Since 2026-11-27 (review 2026-11-26 sub-formats): flights dive onto one of the busiest of 30 hubs (studio/earthdata/cities.json, knob `place`, a hub not dived to in the last 3 nights per recipes.json since nightly's fresh-subject rule keys on `scene`), a 200 km ring and "N planes over <city>, tracked <time> UTC" counted from the file (no hub with 20+: the busiest region, named after a hub within 300 km or the region); snares light only the counted planes. Scene `iss` (weight 2, so flights 4 / quakes 2 / satellites 1 / iss 2): SGP4 finds the ISS (NORAD 25544) passing within 500 km of a hub in the 24 h up to the data (always past, so "crossed" holds), dives there, draws the ground track, the ring of its closest approach, the live distance and height, and says whether the pass was visible (ISS sunlit, city sun 6+ degrees down). Quakes in a cut under 10 s replay only the 24 h up to the USGS feed's own `generated` time when that day holds 5+ quakes ("N earthquakes of M2.5+ in the 24 hours to <date, time> UTC") | scene, palette, spin, hook, place 2026-11-29: `mix: {scene: {flights: 3, quakes: 1, satellites: 1}}`, `cut: full` retired; captions from `campaigns/earth_data/captions/earth-<scene>.txt` (one bank per scene, src/cli.py `BANK_KNOBS`). |
| retro | retro_video.py (library: studio/retro_gen.py, prompts studio/retro/prompts.json, never-use list studio/retro/rejects.json) | retro.vibes.arcade | Kaggle-made (Wan 2.1 1.3B, 480x832, 3 s) PS2-era / Y2K levels, cut on the bar. Opens on one of the most-moving clips; a clip shorter than its bar is slowed, never played backwards; the last 9 frames fade into frame 0 so it loops. A line over the picture (`hook`): spot ("pick one to live in", each place numbered, always one bar a place), memory, none. Screen ps2/crt/vhs/clean with bloom that backs off on bright pictures; frame osd (inside the safe area) or none. Retired 2026-11-24: the media-player frame (covered a sixth of the picture) and the smoke hook (recommendation risk). The transition knob is `trans` (hard, flash, slide, dissolve): it used to be called `cut`, which nightly overwrites with the video length, so it was never learned **Paused (2026-11-26) and spent (2026-11-28)**: its 22 videos used every clip several times (the moon base and the skater are in 5 of the last 6 posts) and shown clips are never re-used now; `hook=none` is off (4 of 4 posts with a line on frame 0 got a test batch, 0 of 9 without); `mixed` no longer draws `menu`. Resume only with new footage | theme, screen, frame, trans, pace, hook  |
| rocket | rocket_video.py | rocket.league.lit | our Rocket League clips: as-is or montage (4 : 1 since 2026-11-27), moments on downbeats. Since 2026-11-27 **asis** starts one bar (1.5-2.5 s) before the clip's labelled moment (`at` in `studio/rocket/index.json`: the second the scoreboard changes, or the decisive save/shot), so the goal lands by 2.5 s, and plays to the clip's end; a short tail gets the moment again at half speed. The slogan flash is gone: a **situation line** is held from frame 0 at y ~290, a statement read off the scoreboard ("0:45 left. 3-3.", `situation()` from the index's clock + score, or its own `line`), never a question. `crop` is a 9:16 window that follows the ball (the index's `track`, from `rocket_video.py track`). New clips: `rocket_video.py goals` finds the scoreboard change, `rocket_video.py label ASSET at= event= clock= score=` writes it (rank: add `rank=` when known) **Never re-shown (2026-11-28)**: every post that re-showed footage got 7-17 views, every unseen one 136-381, so asis plays only an unseen stretch round a clip's labelled goal (5 s at least), montage only unseen moments, else no video (exit 3); each video records `segments`; `campaigns/rocket_league/shown.json` is what the 27 library files showed (matched frame by frame). Left on 11-28: one labelled goal and ~15 lesser moments, so 1 a day until new clips | format, frame, ramp (montage), line (situ, none)  |
| vintage | vintage_video.py | vintage.media.archive | pre-1931 film as an old print. Default layout **strip**: a 35 mm strip on a light box running down the phone (lit sprocket holes, the frames above and below the gate dimmed, whole 4:3 frame shown), rolling the next shot up into the gate on every other cut; or **fill** (cropped full-screen behind a gate). Clips are surveyed once (cached as `<asset>.survey.json` beside the clip): the film's own intertitle cards, black and fades are never used, baked-in black bars are cropped, each cut takes its clip's liveliest stretch, the opener is the clip with most movement x contrast in its first half-second, films alternate, the last cut runs into the first frame (loop). Cuts every 2 beats or every bar, and since 2026-11-27 every shot >= 2 s (so `beat2` is a bar on a fast song), one or two films per video, the abstract films (Ballet Mécanique, Emak-Bakia, Rhythmus 21, Lichtspiel Opus) never the opener nor inside the first bar, and the slate (title and year, inside y 250-420) shown for the first 2 s of every video whatever the knob. A slate gives the film's title and year (year from the index). Tint, crank stutter, grain, dust, hairs, scratches, splice flash on hard cuts; lyrics as a card frame on the strip or a title box; sometimes melts, burns or double-exposes | layout, tint, crank, gate (fill only), cards, trip, pace (beat2, bar), slate, source |
| nyc | nyc_video.py (clip labels: studio/nyc/places.json) | nyc.daily.aesthetic | today's New York (Pexels `nyc_now`, places not people, and Nick's own clips) cut on the beat. **walk** (most): full screen, a hero clip first, a short mood line at the top for the first cuts (`HOOKS`: night, sunset, snow, day), the place's name on each cut and a landmark's coordinates (Wikipedia), mostly one mood per video, cinematic grade with halation and grain; **meme**: the white caption bar, each line written for one kind of shot (`studio/nyc/memes.txt`, `line    needs: <tag>`, 38 lines): the video opens on a clip whose places.json `tags` hold that tag, holds it 2.4 s while the line is read, and cuts mostly to clips with the same tag (fire escape for "private outdoor space", the elevated train for "missed the train by 2 seconds"); lines whose tag no clip has yet (subway car, bodega, scaffolding, rain, ferry, pizza) wait for Nick's clips. walk : meme 1 : 1 since 2026-11-27; **thennow** (off, retired in nightly.yaml until the old film is levelled/sharpened/cropped and there are 5+ pairs): the same place in old film (top, year) and today (bottom), only where both exist (Brooklyn Bridge 1899, East River 1903); **fact** (retired 2026-11-25): the number readable from frame 0 (no count from 0). Every clip was looked at by eye: places.json holds its label (from the picture, not the stock title), mood, hero 0-3 and the clips never used (a person as subject, the I-heart-NY mark, billboards with a face or VOTE). The last cut is the opener running into frame 0 (loop). Text inside x 96-930, y 250-1500. Rebuilt 2026-11-24: old public-domain clips are no longer the everyday picture **A shown clip is spent (2026-11-28)**: the account's record (CQ_USED) takes every clip it has shown out of the pool, a video uses at most 3 (meme) or 4 (walk) clips at several moments each, and a meme line waits while 20 others go out; the 37 usable Pexels clips are ~10-12 videos, so 2 a day until the library grows | kind, mood, look (cine, night, film, clean), pace (beat2, bar), hook (walk), meme (the line's number in memes.txt), fact, pair  |
| tinycode | tinycode_video.py | tiny.code.loops | a few lines of numpy in an editor, and what they draw (13 programs: sunflower, knot, ridges, orbits, interference, lissajous, rose, spirograph, attractor, plasma, tunnel, metaballs, galaxy); the code shown is the code run. Rebuilt 2026-11-27: frame 0 is an empty editor and an empty square under "N lines of python. this is all of it."; the lines type in two a beat (faster if that would take over 1.5 s), the picture lands on the first kick within a beat of the last line, else the next beat, else right then (2026-11-28: it used to wait for a kick however far off and held an empty square to 4.2 s; the account's median watch is 3.5 s), so the picture is up by ~2 s (the program's clock starts there), the `k` token lights on every kick; editor from y 330 in 38 px mono, programs reflowed to <= 36 characters a line, credit at y 1478. Menu: tunnel, rose, metaballs, plasma, attractor x2. **Satisfying, 2026-12-02** ([[research/satisfying-artsy]]): `tiles` (a 12x12 10 PRINT maze, half the diagonals wrong; a wave from the middle flips each wrong tile over like a card until the square is perfect diamonds, ~5 s of picture) and `seeds` (1,200 seeds fly in one after another onto the golden-angle spiral until the sunflower disc is full, ~4 s), both 9 lines, x2 | program, palette, glow, trail | **2026-12-14:** programs julia (a Julia set whose constant goes round a circle), voronoi (14 moving sites, stained glass), kaleido, flow (points carried 24 steps down a flow field), sort (1,600 tiles fly from a shuffle to their place in a rainbow, then reshuffle every 7 s), heart (60,000 points fly in to fill a heart that beats on the kick).
| cinema | cinema_video.py | ascii.cinema.tty | bright public-domain footage (NASA launches and engine fires, Prelinger trains and machines; since 2026-12-02) set in type in a terminal, cut on the bar: a reel is one kind of film (comedy: Keaton/Chaplin/Lloyd; dream: Méliès, Nosferatu, Lost World, Ballet Mécanique, Emak-Bakia, Rhythmus 21, Lichtspiel Opus; launch: rockets, Coney Island, trains). Clips pass footage.blocked() plus the renderer's SKIP list, are surveyed once (`.cinema.json`: motion, contrast, outline, motion centre, cards/black, bars); the opener is the best first half-second by motion x contrast x outline among the films with a nameable subject (the abstract films never open and never play inside the first bar; one or two films per video; every shot >= 2 s; a 2 s top title '<film>, <year>' at y 330 from frame 0: all 2026-11-27), films alternate, each cut uses its clip's liveliest clean stretch, the last cut runs into frame 0 (loop), the crop follows the action. Letters by measured ink with an S-curve so figures stand off the ground; difference-of-Gaussians outlines become | / - \ strokes; a dim wash of the picture behind; new shots type themselves in; kick pushes in, snare flashes the brightest letters. Text (`$ play <film>_<year>.mp4`, credit) under the picture inside the safe area. Rebuilt 2026-11-24. **2026-11-28**: reel odds launch 4 / comedy 3 / dream 2 (the rocket launch is the best post, 211 views and 3 saves; the Méliès openers the floor, 109/40/11, the 11 being the 40's footage again), Méliès' stage films (`STAGE`) never open a video when anything else can; never the same stretch of a film twice on the account (`studio/used.py`: `CQ_USED` in, `segments` [key, start, end] in seconds of the source film out, exit 3 when nothing unseen can open)  **2026-12-02** ([[research/ascii]]): `glyph` knob ink/shape (1:3): shape picks each letter by the shape of the light in its cell (six parts, `asciiviz/glyphs.py`, after Alex Harri) on a near-black page (wash 0.06, black point 0.2), after an edge-keeping denoise, half-strength CLAHE and a running average within the shot, and a letter holds unless another fits clearly better (no shimmer); no $ in the fill. Look odds paper 1 / phosphor 4 / amber 2, crt on 2:1 (learner: paper 0.92, phosphor 1.04, crt on 1.04)  **Second pass, 2026-12-02**: `cell` small/big (1:3, shape letters only; ink stays 12 px): big = 18 x 32 px letters, 60 across, so each letter reads as a letter on a phone; shape-mode tone: S-curve 1.4→1.2, black point 0.08, gentle shape contrast (1.3, 1.2: the strong one crushed sand, foam and skin to dots), faint wash 0.13 so the subject still reads; look `duo` (deep blue / coral / cream; colour prints keep their colour under paper and duo), odds paper 1 / phosphor 3 / amber 2 / duo 3. Shot choice: `subject()` scores each frame for one big clear subject on a plain ground (largest Otsu blob on either side, its size, solidity, separation, minus fine detail everywhere): a face or a figure ~0.4-0.7, foliage and crowds ~0.1, an intertitle 0; it weights the liveliest-stretch search and the opener score (the old outline reward, which loved crowds, is capped)   **Source switch, 2026-12-02** (Dylan: stays its own account, but on footage that turns into ASCII well; posts were 26-132 views, 80%+ skip, the dark 1910s-20s prints murky blobs; the best post ever a colour rocket launch, 213): reels are now `launch` (NASA launches and RS-25 engine test fires) / `machine` (Prelinger trains, cars, machines, Coney Island) / `orbit` (spacewalks, Earth from orbit, rovers, landings) / `comedy`, odds 5/4/2/1; `dream` is off the menu and retired in nightly.yaml. Sources: footage theme `bright` ([[footage]]) plus the old space/archive clips. A clip plays only if `readable()`: median brightness >= 0.25, contrast >= 0.17, 75th-percentile subject() >= 0.3 (silent prints: 0.3/0.2/0.4, so only two Chaplin pieces pass); dim stretches weigh less in the window search; title SKIPs and `SKIP_ASSETS` keep out the pieces that are about people (astronaut tours, spacesuit prep, a webcam interview, machinists' faces, a 1950s drama) and the Medicus 1939 World's Fair reels. Look on bright sources (`CLEAN`): true black page, full-strength CLAHE, black point 0.2, wash 0.12, colour per letter at the source's own hue whenever its median saturation is > 20 (whatever the look; the look tints black-and-white prints), brighter letters (ink floor 0.68), and big even bright areas (sky, steam) thinned by local detail so the subject is not hidden behind a wall of @ or o. `glyph` odds ink 2 : shape 1 (at big cells the ink ramp reads as the picture on a phone, shape as texture), `cell` small 1 : big 4 for both glyphs. On-screen title says what and whose: `NAMED` maps upload titles to `Saturn V launch, NASA`, `RS-25 engine test, 2018, NASA`, `Artemis II launch, 2026, NASA`; Prelinger films get `, Prelinger Archives`; the title shrinks to fit. **Second iteration (review of the PR's samples)**: small letters are the default again (`cell` small 5 : big 1, `glyph` ink 5 : shape 1: small letters read as the picture on a phone, big ones as texture); bright sources use a short ramp ` .:-=+*#%@`; even bright areas (sky, steam) go nearly blank (`flat` 0.95); the crop sits on the subject (survey `ex/ey/sx/sy`: the patch of most detail + movement, SUBJECT_FILL 0.6, never under 42% of the source height, slow push-in); wide stretches (subject box > 80% both ways) and dim ones (brightness < 0.15) count as unusable; the 2018 RS-25 steam-cloud pieces, The Big Train's hands and Coney Island (a child with an ice cream) are out. PR #237. **Split (Dylan, 2026-12-02)**: only the `machine` reel (trains, cars, machines) takes the new path below (readable() gate, subject masks, small coloured letters on the subject, black page; glyph ink 5 : shape 1, cell small 5 : big 1); `launch`, `orbit` and `comedy` render exactly as main did before this PR (glyph ink 1 : shape 3, cell small 1 : big 3 for shape letters only, colour only under paper/duo, main's shot choice, no readable() gate, no crop changes), with the new footage, titles, captions and skips. **Third pass (subject masks)**: `studio/salient.py` runs U²-Netp (Apache-2.0, 4.6 MB ONNX from rembg's GitHub release, SHA-256 checked, cached in `studio/models/`, onnxruntime on CPU, ~0.2-0.28 s at 320 px on 2 cores, every 3rd frame = ~0.08 s/frame). Letters are drawn only on the mask (black elsewhere, `OUTSIDE` 0), the mask's box sets the crop (~60%, never under 42% of the source height, push-in), the subject's own brightness range sets the tone; the survey samples the mask every 15 frames and a shot plays only if the object is 3-70% of the frame and >= 60% one piece (`MASK`). | reel (launch, machine, orbit, comedy), look (paper, phosphor, amber, duo), crt, glyph (ink, shape), cell (small, big) |
| cover, cover_band | cover_video.py, cover_band_video.py (studio/coverviz/) | ascii.cinema.tty (cover, since 2026-12-07; replaces cinema), close__quarters (cover_band, trial reels) | **ASCII cover art** (Dylan, 2026-12-07, after a viral reel: "ASCII cover art for Currents"): top ~55% a moving picture made of letters (77 x 32 cells of 14 x 26 px on black, a colour per letter, a quarter-size glow), a HUD line above it with the song's real tempo, bar and beat from its beat grid and the account's handle, a status line under it (`lines N   <song>`: the code line running now); bottom ~45% an editor tab `<piece>.py` with the scene's own Python (the module below its `# ---` line, syntax-coloured, line numbers), the running line marked `>` with a bar in the piece's colour, moving on one line a beat through `draw()`, the view scrolling with it (studio/coverviz/page.py). 10-15.5 s (CQ_WINDOW clamped to whole bars). Pieces (`scene`): hand-written code scenes, no picture behind them: `dragon` (2026-12-10, dot grid: a dragon curve that folds once more every two beats, rainbow along its length, the count `FOLD = n` under the picture), `crossing` (2026-12-10, the first on the **dot grid**: 96 x 108 square 10 px cells, a dash, dot or stroke in every one with the cell's colour behind it (`BACKING`, `INK` in the scene file); a street crossing in the rain from above, umbrellas cross on bars 1 to 3 of every four, a cab takes bar 4, the signal's reflection turns with them, a ripple under every step), `spill` (2026-12-10: the page is the scene's own code, a ball bounces through it reaching a side wall every other beat, each letter it touches falls and heaps at the bottom like sand, coloured by when it fell), `rally` (2026-12-09: a tennis court at night under four floodlights, seen from behind the baseline; the ball is hit on every beat, every other beat above 104 bpm, and is the one yellow thing; the court's own lines run to the vanishing point) `station` (2026-12-09: a subway platform seen from where you wait, every surface ruled toward one vanishing point; a train comes in, opens its doors, riders step off and on one a beat, and it leaves; the board over the platform reads `NEXT TRAIN  2 BARS` from the song's beat grid, then `DOORS OPEN`, `STAND CLEAR`) and `saturn` (2026-12-09: a ringed planet shaded day to night in a ten-letter ramp with its bands drawn over as strokes, the ring dark where the planet shadows it, a moon that crosses the face and goes behind once every two bars), `lighthouse`, `tunnel` (brightened 12-09), `record` (the fine 3D scenes, studio/coverviz/space.py), `starry` (The Starry Night: a stream function of whirls, strokes along the wind, star halos and a crescent moon that swell on the kick, cypress, village), `wave` (The Great Wave: the crest, a curling lip, claws of w/m, Fuji in the trough, spray on the kick), `earthrise` (a turning, half-lit Earth rising over the lunar horizon); pictures set in letters by code (coverviz/picture.py: five flat tones, edges as | / - \ along the picture's contours, the picture's own colours, a slow push and drift, a flow field that ripples water and sky, a ring on every kick): `great_wave`, `blue_marble`, `wheat_cypresses`, `irises`, `scream` (weights 2/2/1/1/1; `starry_night`, `water_lilies`, `water_pitcher`, `fuji_red`, `awa`, `ryogoku` are in the library at weight 0: too dark or busy in letters); band pieces (BAND): `dance` (the lofi cut-outs as flat letter silhouettes over a purple field of diagonal strokes, a ball of #*=+ rolling on the beat), `education` (the EDUCATION cover), `paris` (the Paris video). On ascii.cinema.tty band pieces are blurred and cut to 3-5 flat tones before any letter is chosen, capped at 1 in 4 (nightly.yaml `cap:` -> CQ_EXCLUDE) and face-checked (studio/facecheck.py: one redraw stronger, then exit 3). On close__quarters (`cover_band`) the cover is drawn as it is, every video is a trial reel (plan.trial). Opener `cover`: none / print / typed (`$ python great_wave.py`). Captions per piece: campaigns/ascii_cinema/captions/cover-<scene>.txt ("The Great Wave off Kanagawa (c. 1831), Katsushika Hokusai, in ASCII" + song credit; band pieces "ASCII cover art for {name} — Close Quarters"), campaigns/cq_band/captions/cover_band.txt. Render ~0.1-0.2 s a frame. | scene, opener | **2026-12-08, fine grid:** scenes may set `CELL = (9, 16)`, `GRID = (60, 120)`; `studio/coverviz/space.py` casts a ray through every letter (camera, ground, ball, post, tube, beam) and `lines()` draws strokes that lie on a surface and lean the way they run on screen. 3D scenes: lighthouse (lamp turns once in two bars), tunnel (a lamp a beat), record (33 rpm, light wedges fixed, needle on the kick); starry / wave / earthrise run on the same grid. `cover_ascii` (cover_ascii_video.py) is the same page with only these six, on ascii.terminal.dreams. Band pieces (cover scenes education / dance / paris, glitch source band, cover_band) are **on since 2026-12-08** (Dylan saw the samples), at most 1 in 4 on the niche pages, face-checked. **2026-12-13** (Dylan sent @terrydjo.arts and @shanef3d as inspo): a cozy scene `nighttrain` (weight 8) joins both ASCII pages — a night-train window with a winter town sliding past up top (cold blue, snow streaking with the motion), and below it the warm lamp-lit car filling the frame: a cat dozing on the sill as a dark silhouette against the lamp, a cup of tea steaming. Our own scene (studio/coverviz/nighttrain.py), painted on the fine 60 x 120 grid with the `ramp` fill so the warm car reads. It also widens the shared cover-scene pool that the 2026-12-13 cross-account dedup fix left tight. Captions cover_ascii-nighttrain.txt / cover-nighttrain.txt.
| alife | alife_video.py | digital.petri.dish | a slime mould of ~1,200,000 agents (each smells the trail ahead, turns to the strongest, leaves its own); the kick makes them run, the snare drops new ones in, the bass widens how far they look. Since 2026-11-27: `CQ_WARMUP` defaults to 10 steps (was 90: the colony exploding out of the seed, its best four seconds, happened before the song), a 64 px opening line true of every video from frame 0 (`line`: 'no brain. no plan.' / 'smell. turn. step. no brain.' / '1,200,000 cells. no brain.'), the HUD in the bottom band and a 36 px credit at y 1476. Since 2026-11-27 (later): a `goal` gives the clip an arc with an end (food 3 : race 2 : none 1). **food**: 3-5 meals (`meals`) inside the ring the colony starts as; it falls in on them, then only an agent fresh from a meal lays much trail, so dead-end veins fade and the ones between meals stay; 'connected: N of M' is measured every frame (connected components of the trail above `THR`), the closing line states the result ('five meals. one network. no brain.' or 'N of M meals joined.'), opening line 'no brain. five meals. watch.'. **race**: two colonies in opposite corners of a walled dish, one meal near the middle (offset at random, so never quite fair), each colony's distance to it on screen, the first whose own trail touches it named at the end ('gold got there on beat 10'), opening line 'two slimes, one meal'. With a goal, start/species/line/sense are not used (sense fixed at 14) and the last 9 frames fade into frame 0. Render of a 15 s clip on 4 cores: none 229 s, food 239 s, race 297 s (old renderer 261 s) | goal, meals (food); start, species, line, sense (none only); palette, steps (not race) |
| satisfy | satisfy_video.py | digital.petri.dish (2 a night beside 1 alife, from 2026-12-02; [[research/satisfying]]) | "oddly satisfying" dishes after Dylan's @artvids reference ("a visual representation of the healing power of time"), simulated as a heightfield and lit like a studio shot: normals from the heights, a soft key from the top left ~33 degrees up with cast shadows marched over the heights, sky occlusion in the grooves, subsurface warmth for foam, sheen, glitter on black sand, env reflections for steel and wet black; top-down, the dish filling the width on black, a whisper of grain. **groove** (the reference, at least 1 a night: `mix: {scene: {groove: 1}}`): the material lives on a 512 x 3072 polar grid in the dish's own frame; the dish turns under a fixed bar through its centre (a turn = 8 beats, 16 on fast songs, 4 on slow); in each column the bar crosses, what stands above the comb's profile is scraped into a pile (drawn ahead of the bar at the angle of repose, up to 26 px tall then wider, so a scraped clump rides along as a bulge), and what is missing is filled back from it less `settle` (0.55, lower when few passes are left, so every dent is under 4% a pass before the end); dug or dropped material slumps to its angle of repose (relative to the comb's profile, so grooves never slump on their own). `disturb` on the strongest beat 1.0-2.6 s in: scoop (a steel spoon digs a 170 x 125 px crater, riding round with the dish while in it, then drops the blob as a lumpy clump just before the other half of the bar), swirl (a steel stylus drags a 2-turn spiral trench with berms), pour (a full spoon pours a stream of grains while the dish turns under it: an arc ridge). The clip is whole turns (half turns if none fit 8-16.5 s) and the tool is gliding in at frame 0 and at the end from the same place, so the end is frame 0 (plus the 9-frame fade). **ferro**: ferrofluid in a dish over a magnet: a black mirror (seen from a camera 1,400 px up, so the softbox reflects as a patch), a bulge over the magnet and a ring on each kick; on the beat the spikes stand up in a hexagonal lattice (58/66 px), ride the bass and kick, follow the magnet round, and lie back down to a mirror by the end. **sisyphus**: a steel ball in a raked sand table draws a rose, each petal from the centre to the rim and back, the ball at the centre on a beat (one petal a beat, two beats on fast songs; 8-24 petals); ends on the finished flower, fades into frame 0. Optional top line (`line` top 2 : none 1) from campaigns/petri_dish/satisfy_lines.txt, credit at y 1476, nothing else. No polish pass (the light is its own). ~0.35-0.45 s a frame on 2 cores (numpy + numba; GLSL not needed) | scene (groove 5, ferro 2, sisyphus 2), material (groove/sisyphus: foam, sand, pink, black), dish (ferro: white, steel, blush), bar (comb, tines), disturb (scoop 3, swirl 2, pour 1), line, opener (none, punch, sweep) | **2026-12-14:** four more sands, `material` azure / mint / lilac / clay (colour only; the audit found sand and pink far ahead of foam and black). **2026-12-19, the progress device on groove** (the page's lead format, to the standard measured from the niche's top reels; knob `progress` counter 5 : none 1, `none` = the old seamless loop, kept as the control): a question top-centre from frame one that never leaves (67 px, one line, campaigns/petri_dish/progress_questions.txt, 28 lines keyed by disturbance; `studio/linebank.py` reads the campaign's recipes.json and never shows a line twice inside 60 days while the bank allows, else the one shown longest ago) and a 124 px counter under the dish, **measured**: the renderer runs the whole simulation once before drawing (~10 ms a frame) and reads the volume out of place at every frame (missing below the comb's profile for scoop and swirl, standing above it for pour); the counter is 100 minus that as a share of its worst, so it reads '100% intact' on frame 0, falls to 0 as the tool works (on the first beat from 0.45 s; the tool is over the dish on frame 0), then 'N% repaired' climbs in a straight line (each pass leaves rem(t)/rem(half a turn ago) of a dent; pour is shaved a layer a pass the same way) to 100% half a turn before the dish slows; it turns green, the turn eases to a stop over 0.8 s and the finished dish is **held 2 s** (no loop fade, no tool coming back). Static camera: no opener (the knob is dropped), `line` dropped too; the dish is drawn at 90% from y 322 so question (y 282), dish, counter (y 1354), label (y 1430) and credit (y 1476) all sit inside y 250-1500. Knob `length`: short 12-14 s (2) or long 35-45 s (1), whole bars; the renderer takes those seconds from the song starting at the section's start, so nightly's `join` stays 30 (too little song left for a long one: made short, and recorded as short). Captions for counter videos: captions/satisfy-counter.txt (`progress` is a BANK_KNOB, ahead of `scene`). tests/test_progress_device.py. ferro and sisyphus are unchanged.
| sandart | sandart_video.py | digital.petri.dish (EXPERIMENT, paused trial target since 2026-12-16; Dylan: "color sand and other weird stuff") | coloured sand in satisfy's light (it imports satisfy's Light, dish and tonemap), knob `scene`: **rake** (a round tray of sand poured in coloured stripes; a steel comb, its pins under the bar, is drawn through on every bar, back and forth with the tines shifted half a pitch, the tray turns a quarter on a beat, two more strokes cross the first: chevrons, then herringbone; the exact tine-line map of marbling applied to the sand's source coordinates, so colours stay crisp; tines leave grooves with berms and push a ridge; frame 0 is 42% into the first stroke; ~10 s at 122 bpm), **pendulum** (a funnel of layered coloured sand on a two-way pendulum over black velvet, x swing = 2 beats, knob `figure` rosette (1:1, detuned 4.5-6.5%) / lissajous (2:3) / star (3:4), the swing dying to ~10%; colour changes every bar, a bead in the line on every kick; 2.2 s drawn before frame 0; ends on the figure with the funnel lifted), **chladni** (a black square plate with ~340,000 coloured grains sprinkled in square rings of colour; modes u = cos(n pi x/2)cos(m pi y/2) +/- the swap on [-1,1]^2, 19 picked by eye; grains drift down grad u^2 and jitter with |u|, a throw on every bar line; a new figure every bar, one step up the list, two when the bass note (pyin on the bass stem) rises; the last bar the most complex; the note, its Hz and the mode under the plate at y 1418; grains thrown past the edge fall off). Measured 2026-12-16 on talk 23-40 s, frames 0-240 (mean |dLuma| a frame / luma std / colourfulness in the dish band): groove 13.3 / 71 / 53, sisyphus 1.9 / 71 / 55, rake 9.3 (5.2 in the first second) / 80 / 49, pendulum 2.3 / 34 / 32, chladni 3.2 / 23 / 15. ~0.35-0.48 s a frame | scene (rake 3, pendulum 2, chladni 2), palette (pastel 3 = the page's winning sands, rainbow 2, desert 1), figure (pendulum), line, opener (none, punch, sweep) |
| soapfilm | soapfilm_video.py | digital.petri.dish (EXPERIMENT, paused trial target since 2026-12-16) | a soap film upright in a steel ring on black: thickness (nm) on a 540 grid carried by stable fluids (270 grid, MacCormack advection plus a clamped anti-diffusion so the fine marbling survives), thin film rises / thick sinks, a slow curl-noise churn, drainage from the top (toward silver and black film); a breath of air on every kick (or every other beat, knob `puff`) swirls it and ruffles the film where it lands. Colour computed: thin-film Airy reflectance at n = 1.33 over 380-730 nm through CIE 1931 (Wyman fits) to sRGB. Pops on a bar line ~13.6 s in: a hole from the thinnest point runs to the ring at 2,600 px/s with a rim of droplets; the last 9 frames fade into frame 0. Measured as above: 2.9 / 32 / 64 (the most colourful of all). ~0.3-0.6 s a frame | puff (kick, beat), drain (slow, fast), line, opener |
| illusion | illusion_video.py | rotation.illusions | a shape made of dots, turning with no depth cue, so the direction is up to the viewer, then flipped for them (cloud, shadow); a flat disc that reads as a cone; a wheel that seems to run backwards at 30 fps; dots that are two sets of turning polygons at once (group; figure: 12 dots = three squares or four triangles, 15 = three pentagons or five triangles, 20 = four pentagons or five squares); stripes that never move under sliding discs (stripes); since 2026-11-27 a dot-wireframe Necker cube turning a quarter turn every two bars, cued by hiding the edges a solid cube would hide, one way then the other (necker); 15 dots walking in place, seen 0.5 rad off head-on with no perspective, cued by the far side drawn smaller, dimmer and hidden behind the body ('walking towards you or away?', walker); a trapezoid Ames window of dots turning full circles, cued by the true far side drawn dim, then the cue removed ('it never swings back', ames). 20 shapes drawn from formulas (8 added 2026-11-28: teapot, umbrella, heart, house, fish, star, note, bike). Since 2026-11-28 (posts watched): free-draw kind weights cloud 6 / shadow 5 / group 2 / wheel 1 / stripes 1 / necker 1 / walker 1 / ames 1 / cone 0, cone also retired in nightly.yaml (nightly's learner picks 9 videos in 10, so these weights rule only the free draws). Every cloud and shadow post (a new object each time) got a batch; group and wheel drew the same picture every time and won only their first post, so the kinds without a shape now start at a random angle, turn either way and take the palette's colours (wheel: 8-16 spokes, all one colour, or the strobe has nothing to fool); `shape` is recorded only for cloud and shadow (the learner saw phantom shapes on the other kinds), but every render offers the whole shape menu; the clip is cut to a whole number of turns and the last 9 frames fade into frame 0 (a seamless loop); `phase` sets when the two cues come: pct = 42 / 62 / 82 % of the clip, secs = undecided 5 s, cued right 3 s, cued left 3 s, 'you choose' to the end; credit 36 px at y 1472 | kind, shape (cloud, shadow), figure (group), palette, ask (cloud, shadow), phase 2026-11-29: `mix:` on kind, cloud or shadow, on rotation.illusions (at least 3 of 5 a night). **2026-12-02 ([[research/rotation-illusions]])**: four new kinds, trials at weight 2: axis (a Lissajous line whose phase slides: it spins left-right and rolls up-down at once, the dual-axis illusion; cued by the near half drawn bright with a gap where it crosses in front, one reading then the other), feet (stepping feet: blue and yellow blocks at one speed over 44 px black/white stripes; the stripes fade to grey and back), pinna (Pinna-Brelstaff rings growing and shrinking round a dot; one square per ring marked red, moving only along its radius), binding (motion binding: a diamond circling under four page-black covers looks like four sliding lines; covers shown grey, then removed, then hidden again). ames weight 2. shadow is now a clean anti-aliased silhouette (2x, smoothed, small holes filled; the 11-30 heart had black square holes) that cross-fades into the dots; new shape `dancer` (a round head, arms out and up, a short flared skirt, the free leg raised and bent); feet go there and back inside x 90-990 so both blocks are whole on screen when the stripes go grey; walker 580 px tall, 19 px dots, stronger far-side cue; cloud's cue lines say 'now the front moves right →'; on-screen lines shrink to fit 960 px. feet and pinna draw in their own colours and drop `palette`. No glow on feet, pinna, binding. Keywords per new kind in campaigns/illusions/keywords.yaml. **2026-12-14, kind `motion` rebuilt from measurements** (trial weight 4; Dylan sent the reel itself, @evolving.ai "pause the video, the dog disappears"; three earlier cuts were guesses and wrong). Optical flow on the reel: the ground is ONE texture of coloured strokes **sliding left at a constant 10 px a frame** (720 wide; spread under 1 px, so a slide, never a flicker), the texture inside the dog moves **0**, and the dog is an animation of a dog running on the spot, about 70% of the width. Ours: a field 1080 x 1000 at y 430 (`MOTION_FIELD`), two textures of the same strokes (bars and a few boomerangs 30-46 px long, 6 px wide, one per 17 px cell, the reel's reds, blues and golds light and dark, about a third of the field black); one slides left `MOTION_SPEED` = 15 px a frame and wraps, the other never moves and is drawn only where the animal is. A stroke belongs to a texture by where its middle is, so none is cut at the animal's edge and no outline exists; both textures are drawn together, one call per colour. The animal is a rig (`studio/gallop.py`): a spine that stretches and arches, chest and hip masses, four two-joint legs with thick tapered limbs that fold as they swing forward, neck, head, ears, tail; stretched out in the air at phase 0, gathered at 0.5, one stride 0.46 s; `hidden`: dog, horse, deer, cat, wolf, fox. No glow, no kick flash, no freeze. Line: "something is running here. can you see it?" / "pause the video. the dog disappears" / "it is only there while it moves". tests/test_illusion_motion.py measures finished frames the way the reel was measured (ground flow -15 ± 1 px, the same everywhere; inside the animal under 1.5 px; the same colours and strokes per area in and out; the outline changes through the stride; every limb thick enough to hold strokes). Next: real locomotion plates (Muybridge, public domain) fetched by an Actions job would beat the rig ([[backlog]]). **2026-12-19, walker rebuilt as the lead format** (the same reference pass; free-draw weight 3, `mix` walker 1 a night): 12-17 s of whole bars whatever stretch nightly gives (it runs on into the song, or starts earlier if the song ends); three beats of text: a question from frame 0 with no cue, the flip on a beat 4-5 s in (a kick when one is there; the cue snaps on in 4 frames and the dots swell once), a closing line on a beat ~3 s before the end with the cue gone. Knob `flipto`: away 2 ('now it walks away from you'), both 2 (away, then 'and now towards you' on a beat halfway), towards 1. Question and closer are a pair from campaigns/illusions/walker_lines.txt (15 pairs, no pair twice in 60 days, studio/linebank.py; recorded as plan.question). `phase` is not used by walker (dropped from its record). Still a seamless loop. Captions captions/illusion-walker.txt (`kind` is a BANK_KNOB where such a file exists). |
| race | race_video.py (scenes in studio/mathviz/: sorts, paths) | algorithm.races | algorithms racing on the same problem, one step each on the beat: four sorts on the same shuffled numbers; breadth-first, depth-first and A* through one maze. Since 2026-11-27: paths 3 : sorts 2 (1659 vs 169 views on math.explainers), the title is on frame 0 at full alpha, the lanes end inside y 1500 and the credit sits in the top band (shared kit.overlay_fixed). **`beats` knob (2026-11-27, through math_video.main): 44 or 24, 24 twice as often.** The race rate is always fitted to the window (the slowest finisher lands on a fixed beat), so a 24-beat race is honest with a smaller problem: sorts runs on 32 numbers (the `bars` knob is dropped from the record), 3-2-1-go on beats 3-6, the last finisher on 17.5, and the podium is the resolve from 18 (the "at a million numbers" lines need beats the short does not have); paths uses a 31 x 11 maze instead of 47 x 15 (bigger cells, a race that reads at the pace), the last one out on 16, the share-of-maze numbers from 17.8 with the A* line under them from 20.5. Last 9 frames fade into frame 0. 2026-11-28: the paths title ("3 ways to escape / the same maze.") was never drawn (its paste sat in a comment) and is now on frame 0; the big "which gets out first?" / "which one finishes first?" moved from y 1600-1700 (under Instagram's caption) to over the lanes before the countdown. Only 2 topics, so nightly's 3-night fresh-subject rule lets the account make 1 race a night whatever per_night says | topic, beats, lineup, maze, bars, theme |
| tests8 | tests8_video.py (scene: studio/mathviz/tests8.py, worlds: studio/mathviz/pix8.py) | 8bit.tests | play-along tests built from the song's own hits, in detailed 2D pixel worlds with parallax, reactive lights and particles (city rooftop, moonlit forest, crystal cave). **pause**: a shape hops round a stone tablet on the hits and fits its hole once a round, on a snare where there is one, for 4, 2, then 1 frame (frame counter on screen; near misses just before); **cups**: follow the gem under three pots swapped on the hits; **memory**: six crystals light in order on the hits, then WHICH LIT 4TH?; **count**: one firework bursts on every snare (from the Ableton project where the song has one, else the drum stem: then the reveal says "all on the drums"); **beat**: a creature lands on every hit, the last landing moved 3-4 frames early/late or left on time, revealed in ms. Instruction from frame 0, a three-beat countdown, then the reveal. Rebuilt 2026-11-24. Since 2026-11-27: every test runs 14-26 s: where 28 of the song's beats take under 14 s (most of the album) it counts in half time, every move still on the song's hits; where neither fits (Talk, 13.8 s / 27.5 s) it exits 3. pause stamps what a paused frame shows (FIT on the fit frames only, MISSED BY N PX in art pixels, MIRRORED); count keeps its bursts in the top 40 % of the sky and turns the world's small lights down while you count (windows, string lights, antenna blinks, dust, fireflies, mushroom glow). `flashes`/`read` retired in nightly.yaml | test, world, crt | **2026-12-08, test `tap`** (half the videos): TAP ALONG, the song's kicks down a left lane and its snares down a right one, each on the line the frame it sounds; level 1 left hand, level 2 both, level 3 the notes vanish halfway; a hit tally, then DID YOU KEEP UP? The other five are watched; this one is played (the reels that lead "rhythm test").
| notes (+ notes_her, notes_him, notes_date, notes_college) | text_video.py (thoughts: studio/notes/lines.txt; the wrappers text_her_video.py etc. point at her.txt, him.txt, date.txt, college.txt) | moth.ate.my.notes (crying.in.trader.joes, grip.tape.thoughts, situationship.notes, dining.hall.philosopher) | **Static gradient cards only (Dylan, 2026-12-01: "we just want the normal this style for all of these text based accounts, no animations, no extra bs")**: one full-frame soft gradient and the whole thought, lower case, big and centred in one face (Figtree 800 / Barlow Condensed / Montserrat ExtraBold), white with a soft shadow or near-black with none (black only on the light gradients), inside x 90-990 and y 250-1500, from the first frame to the last; every decoded frame is byte-identical (x264 `ipratio=10:aq-mode=0:mbtree=0`, no VBV cap). The song is the sound; nothing else is on the card (no song label, handle, timestamp, app chrome, sticker, progress bar). A line with a written pause (a blank line, a second line or a "/") sets its payoff under the setup after a half-row gap; a one-liner is one block. Length kept from the two-beat cards: 9 s at most when beats() finds a setup and payoff, else 7 s. A line is never reused until all are. Each page has at least four gradients, none shared: moth dusk / orchid / peach / berry; trader.joes rainbow / citrus / blush / sorbet; grip.tape meadow / lagoon / reef / cobalt; situationship sunset / flamingo / ember / mauve; college mint / sky / tangerine / lilac. **Retired 2026-12-01** (and in nightly.yaml `retire:` so stock in them is never booked): the notes-app page (`look: notes`), college's cream paper card (`look: paper`), grip.tape's dark asphalt, the two-beat on-beat payoff reveal (`reveal: beat`), the Remotion engine (`engine: remotion`, NotesCard.tsx), and the drifting / kick-breathing gradient, grain and loop fade. The clip's recipe carries `plan.caption` (the card's own line, or its first beat when the block was written with a pause), which src/cli.py puts first in the post's caption ahead of the bank's credit + hashtags line; `kind` is read off the line, not chosen | line, look, ink (white, black), face (round, tall, strong), kind (song, friend, self, list, two-beat; recorded, steerable only through which unused line is picked) |
| blox | blox_video.py (scene: studio/animkit/skills/blox/story.html, three.js through HyperFrames; voices: studio/voice.py Kokoro) | what.if.town (campaign lowpoly_stories, 2 a night from 2026-12-19, beside 1 old `lowpoly`) | the rebuild after Dylan called the low-poly look "not nearly high quality enough" and Muse measured the 'in this town' reels: a rule with a cost, a plant in the first seconds, a twist near the end, told by Red in the first person (am_puck) with Blue's lines in his own voice (am_eric), one big caption word at a time (keywords yellow, a speaker's words in his colour), a cut on every beat between wides, close-ups, a bedroom, a classroom and boards with writing in the world, an optional counter HUD, the song ducked 15 dB under the speech and credited from the last shot. Roblox-like avatars in the duo's hats with faces and poses; GTAO, bloom, depth of field; the 3D picture is drawn at 0.75 (`CQ_BLOX_SCALE`) and stretched, the words stay full size (~25 min a video in Actions). `sz` in a shot gives a character a lasting size (lies, grow). 25-45 s, its own length from the window's start (WHOLE, STORY, SPEAKS, OWN_CREDIT; `join: 44`). Stories (STORIES in the file; rewritten after Muse's critique the same day, the writing rules are in the comment over STORIES): words, bro, lies, grow, sleep, soup, chalk, dream. Without Kokoro the clip records voice off and is not booked. Captions: captions/blox-<story>.txt (BANK_KNOBS `story`), blox.txt the fallback | story, voice |
| reveal | reveal_video.py (outlines: studio/reveal/shapes.json, built by studio/reveal/build_shapes.py) | fourier.reveal (campaign circle_atlas, from 2026-11-26) | a country's outline (Natural Earth 1:110m, public domain) drawn by its own Fourier series: 3 circles, then more, biggest terms first, up to 150; each stage is one full turn on the beat grid (up to seven stages; since 2026-11-27 stage one is one bar, two beats when a bar runs past 2.5 s, so a hint of the shape shows inside ~2 s; since 2026-11-28 every later stage is two beats and the video ends 3-4 beats (>= 2.4 s) after the name, whatever stretch nightly gives it, so every video runs ~8-12 s at the pace of the 1,435-view Finland (12 s, 17 circles by ~3 s) and not the 157-view Great Britain (23 s, the name at 20 s)); easy countries 6 : 1 over hard until 2026-12-18 (a hard country nightly picks is drawn again at those odds), 3 : 1 after; the circle count and the mean distance from the real outline (share of its size) are computed; then the real outline fills in and the name appears; the last 9 frames fade into frame 0. Stretches under 12 beats are skipped (exit 3). **`finish` (2026-12-02, own dice, [[research/satisfying-artsy]])**: fade (as before) or flood: the pen closes the loop with a flash ring, then the real outline fills with the pen's colour from the bottom up, a wavy surface rising to the brim in 0.8 s, and the name lands the moment it is full. **`length` (2026-12-19, long 3 : short 1, own dice)**: short is everything before this sentence, kept for comparison. **long** is the standard a research pass measured from the niche's top reels: 30-45 s; the circle count doubles 1, 2, 4 ... 256 (nine stages, 1 and 2 circles ~2 s each, the rest ~3-5 s, every stage starting on a beat); the real outline as a faint ghost behind the drawing from frame 0 (`GHOST` 0.22 of the way from background to text colour); top centre, small: "No. 045 · level: hard" (the series number, `CQ_SERIES` from nightly, kept in recipes as `series`) and "guess the country before N = 32" (N = the first stage within 0.75% of the outline, 16-128, so the line fits the shape); bottom centre, large: "N = 16" (96 px) and "error 6.4%" (56 px; the mean distance from the real outline as a share of its longer side, computed per stage, falling at every doubling on all 159 outlines); under them from frame 0 a drawn headphones mark and "Talk — Close Quarters" (the `credit` knob is persistent or both here, never none); the fill starts on the best downbeat 27-41 s in (`long_plan`: downbeat, first of 2 or 4 bars, a kick, drums coming up, near 33 s), then the filled, named shape is held 2.5 s ("No. 045 · country", the name, "outline: Natural Earth") and the last 9 frames fade into frame 0. nightly burns no end card over it (`own_credit` in the video's record). The renderer takes its own seconds from the song, from nightly's t0 (`long_window`; the latest section with room when the song ends first), so `reveal` is in nightly's WHOLE and `join` is 45; where no 30 s can be had it draws short and records `length: short`. **Subjects (2026-12-19)**: 159 outlines, 112 countries and 47 US states (`kind` in shapes.json; states from studio/data/us_states.json; the builder's rule and its left-out lists are in build_shapes.py; `drop` in shapes.json is the never-draw list); hard 3 : 1 over easy; nightly keeps every subject of the last 60 days out (`REPEAT_DAYS`, a video is skipped when none is left) and makes countries and states take turns (`same_kind`). Captions for long videos: `captions/reveal-long.txt` (cli `BANK_KNOBS` has `length`); short ones keep captions.txt. ~0.15 s a frame | country (the subject, a country or a US state; level easy/hard follows from it), palette, ask (short only), finish, length |
| stare | stare_video.py (pictures: studio/stare/scenes.py) | eye.trick.lab (campaign stare_lab, 2 a night beside 1 hue since 2026-11-28: the two posts with numbers are both stare·colour, ~1,580 views, 9.5 s watch) | stare-at-the-dot illusions on a mid-grey page: colour (a seeded landscape with its Lab colours negated, then its lightness only on a beat 8-14 s in), spiral (a six-arm log spiral at a steady 0.55 turns/s, then the still landscape), chaser (12 blurred discs, the gap stepping on 16th notes, at most ~11 a second; the gap stops at the end). A ring fills round the dot and a countdown runs while you stare; the line after is true of the picture. In WHOLE (never cut shorter). Frame 0 is 2.5 % large and settles over 3.2 s, and the dot swells on the kick, so the first seconds are not a still. Since 2026-11-28 a kind records only the knobs it shows (spin: spiral; scene: not chaser). **Rebuilt 2026-12-19 to the niche's standard** (its top stare reels run 60-75 s with a long quiet stare and counted-down digits; this page's own winner sat on a calm continuous sound, its losers had a rap vocal under "hold still"): `length` long (weight 2: the switch on the first bar line 50-54 s in, then 9 s on the grey picture, ~60-63 s) or short (weight 1: a bar line 8.5-10.5 s in, then 4.5 s, ~14 s); the renderer takes its 64 s (15.5 s) from the START of the stretch it is given and reads on past its end (a song with less than that left is taken from earlier; one under 64 s comes out short and says so), nightly `join: 64`; ONE calm instruction for the first 5 s (LINES, eight of them, the next one each video: nightly.py `TURNS` passes CQ_TURN; never "stare long enough..."), then nothing to read but the countdown, 150 px digits at y 1352 under a 900 px picture (y 360-1260; credit 1484); a short payoff line with the switch (PAYOFF, turning too); **always instrumental**: the renderer mixes Drums + Bass + Other itself (drums at a quarter until the switch, whole from it; one measured gain to about -15 LUFS, no loudness riding), records `audio: instrumental`, exits 3 without stems, and nightly.py leaves its sound alone (`OWN_SOUND`) and burns no end card over the dot (`OWN_CREDIT`). The 8-14 s `hold` knob is gone. At most ~1 in 5 of the page's posts (1 of 6 a night; tests/test_eye_trick_standard.py) | kind, scene, spin, length, disc |
| ebru | ebru_video.py | marbled.by.math (planned, paused: [[ready-pages]]) | paper marbling by the exact maps of mathematical marbling, drawn backwards per pixel at 1.5x (each pixel traced back through every move to its drop): drops land on beats (8ths too under 113 bpm) and push the older ink into rings by C + (P-C)·sqrt(1 + r²/|P-C|²); then 1-2 strokes of two beats each: comb (tines drag ink by a·l/(d+l), alternating for gelgit), wavy comb (sideways shift A·sin), stir (a turn falling off from a ring). Every move keeps each drop's area, so the end line ("nothing was mixed" / "every drop still covers exactly the area it landed with") is true. Patterns: stone, gelgit, nonpareil, tulip (3-4 bullseyes and one line through: hearts), stir, wave. First 4 drops (one per bullseye) are already down at frame 0; counter drops/strokes; last 9 frames fade to frame 0. Under 16 beats exits 3. In WHOLE | pattern, palette, bath |
| measure | measure_video.py | eye.trick.lab (campaign stare_lab, off since 2026-11-28 until stare and hue have 5 posts each, captions/measure.txt); ruler.says.no (planned, paused: [[ready-pages]]) | one classic illusion drawn in code, asked, then measured: mullerlyer (equal lines, fins out / in), ebbinghaus (equal discs ringed by big / small discs), ponzo (equal bars between converging rails), jastrow (two identical curved tiles), cafewall (offset black/white rows, grey mortar), hering (parallel red lines over rays), grey (two squares of one grey on a dark-to-light ground). The question holds ~4.6 s with a filling bar; then on the beat the surroundings fade (u beats, u*step >= 12 frames), the pieces slide together, a ruler measures them; the numbers are the drawing's own (px of the 1080x1920 frame; the grey's RGB read back off the frame). The surroundings return ('measured. still looks wrong.'); last 9 frames fade to frame 0. 11-13 s. Too short exits 3. In WHOLE | kind, palette (paper, chalk, blueprint), flip |
| hue | hue_video.py | eye.trick.lab (campaign stare_lab, 1 a night, captions/hue.txt); colour.lies (planned, paused: [[ready-pages]]) | one classic colour illusion drawn in code, asked, then proven. Rebuilt 2026-11-30 ([[research/munker]]): munker (2 x 3 identical spheres or discs in a whole field of two alternating saturated colours, 12 px, no gaps; on the left the targets fill the B stripes so A runs over them, on the right the reverse; weight 4), confetti (scattered identical pale grey dots in the same kind of field; weight 3), bezold (one colour under thin black lines and under thin white lines; milder, weight 1). **Since 2026-12-19 (the niche's top reels: question, held proof, one sentence)**: the question holds alone ~4.4 s with a filling bar, its wording from a bank per kind (ASKS: 12 munker, 10 confetti, 8 bezold) that turns with every video (nightly.py `TURNS` passes CQ_TURN, the account's count of the style), so a headline returns only after every other one; then on the beat an eyedropper marks the same pixel of a left and a right target and two patches fly up to where the question was and slide together into ONE proof bar (420 x 132 at y 272, a tick above and below the join, no seam) while the stripes in front fade off the targets and the ground goes grey; the proof is held ~3 s with both hex codes read off the frame and '=' between them (y 396; '≠' would be drawn if they differed); then the stripes come back and one payoff sentence takes the proof's place (PAYOFFS, 13, turning: 'same hex. your brain did the rest.', ...; ~9-11.5 s); last 9 frames fade to frame 0. The lines are written into the clip's .json (`lines`), not knobs. Variety: `stripe` 12/14/16 px, `grid` six/four/two targets a side (192/232/310 px), `shape` sphere/disc/square, four more munker sets (om_teal, rg_gold, rb_violet, yb_green) and two confetti (ob_grey, rg_grey). `voice` (off | on, weight 0 for on: only CQ_KNOBS or a nightly `mix: {voice: {on: 1}}` turns it on): Kokoro reads the question and the payoff over the song (studio/voice.py mix, singer muted under the speech; no Kokoro or a failed mix records off; a voiced clip keeps its mix and gets the AI-voice caption label); not heard yet, Kokoro runs only in Actions. No polish pass (a grade or vignette would make the codes untrue). 11-12.5 s. Too short exits 3. In WHOLE. Out of rotation, still drawn with CQ_KNOBS: contrast (a grey square on two grounds: too weak at phone size) and cast (grey ball behind a coloured filter). Every set was renamed on 2026-11-30 and the old names are `retire:`d in nightly.yaml | kind, set, page (dark, light), flip, shape (munker: sphere, disc, square), stripe, grid (munker), voice |
| fluid | fluid_video.py | physics.bounce.lab (campaign physics_sims) | a wind tunnel: air pours down past an obstacle (the song title in block letters, guitar, note, headphones, paper plane, cassette, cylinder, a stalled wing; since 2026-11-28 also a microphone, a rocket, a heart, a lightning bolt, a seagull), solved by lattice Boltzmann (D2Q9 + Smagorinsky), the inflow gusting on every kick; seen as speed (colour + flow streaks), vorticity (spin) or smoke. Since 2026-11-27 frame 0 asks the question the picture answers, for that obstacle in that view, held for the whole video at y 300 ("which way does the air spin behind a paper plane?", "where does the air go fastest around headphones?", "what does a guitar do to the wind?"), with the name small under it ("Paper Plane Wake Formation · Navier–Stokes simulation"); "sound on: every gust is a kick" is always on (y 1238, over the colour key); the equations are 560 px wide, below the credit. In VISUAL, so the cut knob offers short and tight (the learner's cut prior leans short). **2026-11-28** (posts since 11-24): every post over 600 views was a shape you know at a glance shedding big vortices, mostly in the vorticity view (guitar 1,369, plane 1,280, headphones 632; the wing in speed 623); the cylinder (138), the title (166), the note (163) and the cassette in smoke (131) were the floor. Five shapes added (mic, rocket, heart, lightning bolt, seagull: 13 obstacles, so the 3-night fresh-subject rule still leaves 3 a night); free draws: guitar/plane/headphones 3, the new five 2, the rest 1, cylinder 0; view vorticity 3 : speed 1 : smoke 0; nightly.yaml retires cylinder and smoke. The question is held to two lines (the font steps down from 66 px; "headphones", "a paper plane" and "a wing tilted 22°" made three, and the third line and the name ran into the obstacle) and the obstacle is moved down until it starts 40 px under the name line. The mic and the rocket lie across the wind (along it they shed almost nothing, like the cylinder). The gust line says "kick" only when the gusts are the kicks ("every gust is a drum hit" when they follow every drum onset). Captions (captions/fluid.txt) never name one obstacle or view: they cannot see the knobs. **`scene` (2026-12-02, own dice, tunnel 3 : pour 1; [[research/satisfying-artsy]])**: pour = paint poured into a glass vessel until it is exactly full (`studio/pour_sim.py`): a falling-liquid cellular automaton on 270 x 480 cells (said on screen: never "Navier-Stokes"), each cell falls, slides its own way or runs sideways until stopped, so it levels like a liquid; a new colour every bar (layers); the stream follows the kick; exactly as many cells are poured as the vessel holds (only cells paint can reach count), all by 2 s before the end with the last 6% a trickle, so the last cell lands in the neck, the glass flashes and the top line turns into "full on bar N. not a drop spilled."; "N% full" is counted from the grid. Knobs `vessel` (flask, bottle, guitar standing on its end with pegs, sound hole and strings, light bulb upside down) and `paint` (sunset, candy, ocean, neon); obstacle, view, palette and gust are dropped from a pour's record. Opener typed: `$ pour --paint --into guitar`. Captions captions/fluid-pour.txt (BANK_KNOBS scene), keywords fluid-pour. ~0.25 s a frame | obstacle, view, palette, gust (kick, drums); scene, vessel, paint |
| angle | angle_video.py | one.angle.only (planned, paused: [[ready-pages]]) | an impossible object that is real, built in 3D in code and drawn by a small z-buffer renderer in the file (orthographic camera, flat light fixed to the camera so the three faces get three tones, 2x supersampled, no outlines): triangle (the Penrose triangle: beams along x, y, z whose near end lies on the line of sight through the far start, so from the view along (1,1,1) it looks closed) or cubes (the same path as separate cubes, Reutersvard). Wherever the far first beam must pass in front of the near last beam, the near beam is cut by the planes of the far beam's sight-line prism (all containing the line of sight, so edge-on from the magic angle: how the real sculptures are cut). The question holds ~4.4 s with a filling bar; on the beat the camera swings round (yaw 22-30 deg, pitch 16-22 deg, 3 moves), a dashed line joins the two ends and 'gap: N beam widths' is the model's own distance (L x sqrt 3); holds ('it was never closed.'), swings back ('it only closes from this one angle.'); last 9 frames fade to frame 0. 12-14 s, ~0.55 s a frame on one core. Too short exits 3. In WHOLE. Light polish (the measure look) | kind (triangle 2:1 cubes), orient (a-f: three turns of the picture, each mirrored; the nightly subject), palette (clay, slate, mint, sand), turn (left, right), size (beam length) |
| depth | depth_video.py | hidden.in.dots (planned, paused: [[ready-pages]]) | an autostereogram (magic eye) drawn in code: a periodic texture strip P px wide (FFT noise in four colours plus a speckle, periodic so no seam), and each pixel copies the one P - D*z to its left (D = P/5, z = the hidden shape's height: flat plane or distance-transform dome). Shapes are ours: heart, star, moon, bolt, notes, ring, fish, house, digits 3/5/7/8. The question holds ~6 s with two guide dots one repeat apart and a filling bar; on the beat a copy slides one repeat to the right (3 moves), then the page goes dark except where picture and copy differ (exactly the shape: elsewhere the difference is 0 by construction, checked at render), the answer is named, the picture returns ('now look again.'); last 9 frames fade to frame 0. ~16 s, ~0.05 s a frame. No polish pass. Too short exits 3. In WHOLE | shape (the nightly subject), kind (mesa, dome; `flat`/`round` until 2026-12-16 tore the picture and are retired), texture (confetti, reef, ember, moss, mono), repeat (112, 120, 128), pulse (off 2:1 on) |
| turing | turing_video.py | two.chemicals (planned, paused: [[ready-pages]]) | Gray-Scott reaction-diffusion on a 135x240 torus (A feeds at F, B eats A and is removed at k, A diffuses twice as fast; 3x3 Laplacian), upscaled 8x cubic, soft threshold, a little relief lit from the top left. Patterns (F, k): spots (.037, .065), maze (.029, .057), coral (.0545, .062), holes (.039, .058). Four round drops at frame 0, one more on each kick of the question (at most 10, each with a ripple), 3 steps a frame while asking (~4.5 s, filling bar, F and k shown); on the beat ~45-70 steps a frame for ~3 s with the step count, then the answer; a disc is wiped on the beat over one move ('scratch it.') and regrows ('it grows back.'); Turing line ~2.6 s; last 9 frames fade to frame 0. ~15 s, ~0.08 s a frame. No polish pass. Too short exits 3. In WHOLE. A 'stripes' preset (.037, .060) was dropped: it reads the same as coral | pattern (the nightly subject), palette (ochre, chalk, reef, moss, neon) |

Open PRs adding styles (not merged at the time of writing): sorting/maze races for math (#77), goldfish for ascii (#79).
See [[backlog]].

**Fact reels, both accounts, from 2026-11-27: 12 s at most** (`MAX_S`, reviews/2026-11-26/archive.md 1-2: under 10 s
completed at 0.41-0.50, the old 18-22 s reels at 0.16-0.2). `plan_cards`: the headline on frame 0 (2.2 s, up to 3.4 s
for a long one), then at most two slides (`SLIDES`) at their reading time, a second only when it still fits; part 2
starts at the first slide part 1 did not tell. The reel ends on the last fact and loops to the headline. The "rest is in
the carousel on our page" card (and the caption's carousel line) only when that carousel is really up on the account
(`carousel_up`: in posted.json with its post published) and the card fits; the carousel job is off, so new specs end on
the fact.

**nostalgia.hub.vhs fact reels** (`post_factreel.py` over `liminal_video.py`, cards by `studio/cards.py`): the same timing as psychedelic.station's; the headline card is fully on screen on frame 0 (it used to fade in, so the cover was an empty corridor) and the cards stay clear of the right-hand 150 px. A nostalgia carousel spec may name the room its reel is set in (`"place": "mall"` for Blockbuster, `lab` for AIM / Encarta / LimeWire ...), passed as `CQ_PLACE`. The retro carousel's last slide is a statement, not a save/follow ask.

**psychedelic.station fact reels** (`post_factreel.py` over `psy_video.py`): the carousel's headline is on screen
from frame 0; each slide stays up for its reading time (1.2 s + 0.26 s a word, 3–5.5 s), within the 12 s above; the
caption opens on the carousel's hook minus its "slide N" sentence (or a spec's own `reel_hook`). Carousel specs:
every fact sourced in the spec's `sources`; no dose amounts or sourcing information on any slide; no follow-asks.

## Settings after the 2026-12-06 review

The style rows above keep their history; what changed on 2026-12-06 ([[reviews/2026-12-06]], studio/nightly.yaml):

| style (account) | per night | `mix:` | newly retired (n, median views) |
|---|---|---|---|
| illusion (rotation.illusions) | 6 (was 5) | kind: cloud or shadow 3, ames 1; 2 the learner's (axis/feet/pinna/binding/walker on trial) | kind wheel (3, 474), group (7, 314); cone already |
| tinycode (tiny.code.loops) | 5 (was 2) | program: seeds, plasma, tiles or metaballs 3 (never twice a night) | program interference (3, 229), tunnel (4, 189), spirograph (3, 155) |
| satisfy (digital.petri.dish) | 4 (was 2) | scene: groove 3; 1 the learner's | none (ferro n=1) |
| alife (digital.petri.dish) | 1 | | none |
| stare (eye.trick.lab) | 2 | | kind chaser (6, 191), spiral (5, 155): colour only |
| hue (eye.trick.lab) | 2 (was 1) | kind: munker or confetti 1 | none (bezold n=1) |
| ascii (ascii.terminal.dreams) | 5 | | scene jelly (6, 179), goldfish (4, 170); `WEIGHTS` 0 for both |
| fluid (physics.bounce.lab) | 3 | | obstacle note (3, 165), title (3, 161), airfoil (4, 150) |
| stopit (physics.bounce.lab) | 1 | | thing car (3, 177) |
| lofi / cursor / cutout / mv (close__quarters) | 1 / 0 / 0 / 0 (`keep_stock`) | | |
| producer / mv (dylancantor23) | 1 / 0 (`keep_stock`) | | |
| glitch, nyc, cinema | 1 each (were 2, 2, 3) | | |

`mix:` on a style's **subject** knob (tinycode's program) now keeps a group's pick off tonight's subjects, and off the
no-repeat window where the group allows (studio/nightly.py `mix_for`). A target with `per_night: 0` and `keep_stock: true`
makes nothing new but its library stock stays bookable (src/cli.py `_retired_clips`).

## Captions

A post's caption is chosen in `src/cli.py` render: the clip's style bank (`captions/<style>.txt`, or
`captions/<style>-<scene>.txt` for BANK_KNOBS), else the song's, else the campaign's; a text page's card line opens
it (`_clip_cards`); then the funnel's ask, the AI-voice label, and the first comment (credit only, no tags).

- **Five hashtags, caption and first comment together** (Instagram, December 2025). Banks keep 3-5 specific tags
  (nostalgia and retro_arcade were cut from 6-7 on 2026-11-30); `src/captions.py cap_post` trims anything over five
  at render and again in the Instagram publisher (caption first, the comment gets what is left);
  tests/test_caption_keywords.py checks every bank.
- **Search keyword line (`kw`, 2026-11-30).** Instagram search reads the caption's plain words, so niche posts can
  carry one line of 3-6 search terms right after the main line and before the credit/hashtag line:
  `line` = `fluid simulation · wind tunnel · airflow · computational fluid dynamics`, `brackets` =
  `[fluid simulation] [wind tunnel] [airflow]`, or `none`. The lines are in `campaigns/<slug>/keywords.yaml`, keyed by
  the clip's style or `<style>-<value>` for a knob in `KW_KNOBS` (scene, kind, topic, test, reel, source, place, field,
  format), which wins over the plain style. Every line under a key must be true of every video that key can land on;
  a clip with no key gets no line (ascii has keys per scene only, so a new scene gets nothing until it has one; physics'
  retired pendulum gets nothing). The test's `SUBJECTS` table lists the words that name one scene, so a quake line can
  never say "satellite": add a new scene's words there with its key. Band accounts (cq_band, cq_producer,
  the.loose.change) and the notes pages have no keywords.yaml. Scored by learn.py as `knob:kw` ([[learning]]). The
  video does not change.

## Shared conventions

- Output 1080×1920, 30 fps, H.264, the song's audio clip muxed in (`beat.audio_clip`).
- `beat.load(slug, t0, t1)` gives per-frame stem levels, kick/snare/hat frames and the beat grid; renderers move
  on those, not on guesses.
- **Finishing pass (2026-11-26, `studio/polish.py`).** Most drawn renderers wrap `Video.frame` with
  `polish.wrap(Video.frame, '<look>')` (math/race through `mathviz/kit.render`): bloom on coloured light (white type
  barely glows, `white=`), fine per-frame grain weighted to the mid-tones, a grade, a vignette, a slight red/blue
  split at the edges on some. One recipe per look in `LOOKS`; `CQ_POLISH=0` turns it off. Never on the illusion pages.
- **Real shaders (2026-11-26, `studio/gl.py`).** GLSL fragment shaders drawn off-screen through EGL + Mesa llvmpipe
  on the CPU runners (`moderngl`; studio.yml installs libegl1/libgl1-mesa-dri every night). ~30 fps at 1080×1920 for a
  light shader; `ss` supersamples. psy's fields are `studio/shaders/psy.glsl` at full size (was numpy at 432×768,
  still the fallback with `CQ_GL=0`).
- A `.json` beside each video records its knobs (and footage keys); nightly copies it into `recipes.json`.
- A credit line `♪ title — close quarters` inside Instagram's safe area (y 250-1500, left of the right-hand 150 px): at
  y ~1470 on most renderers (fluid 1466, hue 1482, measure 1470, reveal 1470, stare 1484, illusion 1472, alife 1476,
  tinycode 1478, psy 1450), in the top band on math/race (40, 268), ascii (24, 270 or in the status bar) and liminal
  (70, 328, under the tape label). Moved there 2026-11-27: nine renderers drew it under the caption, psy and liminal none.
- No engagement bait in on-screen text. Lyric styles show lyrics only where timing was verified.
- **Lyric sync (2026-11-24, `studio/sync_check.py`).** Every renderer that shows lyrics reads them through
  `sync_check.load_lines(song_dir[, own lines file])`, never `json.load('lines.json')`: a line whose sync is not
  proven (line_conf < 0.5, its own words off their vocal onsets, or its section failing the gate) comes back with every
  word at its first word's time, so it appears whole and never word by word; words past the end of the vocal stem are
  dropped. nightly gives a lyric style only sections that pass both `min_confidence` and the sync gate, and sets
  `CQ_LYRICS=none` for a picture style on any other stretch (vintage, lofi and cursor honour it too, own lines
  included). When picking the line on screen, **the latest line that has started wins**: taking the first match let a
  line lingering 0.25 s (cursor: 0.5 s) past its end hold back the next line, whose first word then showed ~0.28 s
  late on two line changes in three. Words ink `LEAD` (40 ms, in lines.json) plus up to 30 ms (the renderer's
  look-ahead) before they are sung; checked end to end on a muxed producer mp4 (ink within one frame of lines.json,
  audio starting 4 ms from the window start, ink a median 59 ms before the vocal onset).

## stopit
`studio/stopit_video.py`, on physics.bounce.lab (2 a night, from 2026-11-25). "Can you stop this?": one thing, one loop.
The camera drives down a low-poly street (numpy/OpenCV, no game footage, no Blender); a car, bollard, crate or cone
stands on the road; we hit it on a beat, it flips up ahead of us, crosses its own traced silhouette (the red line)
exactly once on a later beat, then passes over us and the loop restarts on an empty street. Two bars a loop; the
clip is whole loops. The aim is solved so the line sits clear of the title and the thing has left the picture
before the loop ends. Approved by Dylan from a sample. No "guess the plate" or comment asks.
Knobs: thing (car/bollard/crate/cone), sky, ask (the line under the title).
A stretch where no throw crosses its line in frame is skipped (exit 3; 2026-11-27, after a car went out with its line
drawn as a dot in the corner). One a night since 2026-11-26. Captions (captions/stopit.txt, 2026-11-28) name no thing and
promise no fixed number of beats between the throw and the fit: the caption cannot see the knobs.

## marble
`studio/marble_video.py`, on physics.bounce.lab (1 a night, trial from 2026-12-13, Dylan sent a @thisismy.labs "2048 /
guess the animal before 8,192 marbles land" reel as inspo; **reworked 2026-12-13** after his note "that's not how the
marble doubling worked"). The real 2048 mechanic, done honestly: the board is exactly **128 x 64 = 8,192 cells**, and the
live marble count **doubles on the beat** — 4, 8, 16, 32 ... 4,096, 8,192 — each wave dropping as many new marbles as are
already down. The big number up top is that real count (so it genuinely doubles), and when it reaches 8,192 the board is
full and the number becomes the animal's name ("FOX"). The cells do **not** fill bottom-up; they fill in **ordered-dither
(Bayer) order**, so at every count the marbles are an even spread across the whole board and the hidden animal resolves
**coarse-to-fine, low density to high, like a photo loading** — a sparse sketch at 256, readable by ~1,024, crisp at
8,192. Each cell takes its colour from a coloured animal silhouette on a deep board, so the animal appears out of the
noise as the density climbs. Landed marbles are glossy and stamped onto the canvas once; the falling ones (flat discs,
cheap — the last wave is 4,096 in the air at once) ease into their cells over 9 frames; the kick flashes the board.
Everything is drawn in numpy/OpenCV — no game assets, no footage; the waves land on the song's own beats. Knobs: `animal`
(fox, cat, rabbit, owl, duck, fish, elephant, bear, penguin, frog — the freshness subject) and `board` (navy / slate /
forest). polish look 'marble'. Every animal colour is checked to contrast with every board (tests/test_marble.py), so the
shape can never vanish into the background; penguin is a near-black silhouette for that reason. tests/test_marble.py also
locks the doubling (the count hits each power of two) and the even-spread fill (an early prefix covers the whole board,
top to bottom — a pile never would). Captions captions/marble.txt name no knob.

## smoke (seasonal)
`studio/smoke_video.py`, on physics.bounce.lab (1 a night, seasonal from 2026-12-13, Dylan sent a @quantalgebra "Santa &
Navier–Stokes smoke simulation — a blocked flue, a build-up, a blast" reel as inspo). A **real 2D buoyant smoke sim** of a
chimney on a snowy roof: a compact stable-fluids solver (semi-Lagrangian advection via `cv2.remap`, a Jacobi pressure
projection, buoyancy `-βT` and vorticity confinement) on a 240-wide grid over the sky above the chimney mouth. The flue
is **capped** (a solid bar), so warm smoke builds up under it — each beat packs more in (the pressure rises) — and on a
**downbeat ~mid-clip the cap blows off** (a hard upward impulse + a hot dense burst) and the smoke erupts into a plume
that rises and curls. A noise field carried by the flow breaks the density into **wisps** (not a blob); smoke flows out
the top/sides (`BORDER_CONSTANT`) so it never fills the sky. The scene is drawn: night sky, moon, snow, a snow-topped
roof, a brick chimney, and **Santa** (the public-domain figure, drawn from scratch — red suit, white trim, hat, beard)
who throws his arms up on the blast. The **Boussinesq Navier–Stokes + heat equations** are typeset at the bottom
(matplotlib mathtext). Subtitle flips "a blocked flue — pressure building" → "the cap blows — the blast". Knobs: palette
(ash / warm / ember smoke) and snow (calm / blizzard). polish look 'smoke'. **Seasonal — retire after the holidays**
(nightly.yaml note). Captions captions/smoke.txt. Verified in tests/test_smoke.py (solver stays finite, the plume rises
after the blast, the blast lands mid-clip, the equations render).

## lowpoly (what.if.town)
**Since 2026-12-06 the page is about making and marketing music** (Dylan: "music marketing and producing with common
jokes of the two"): `studio/lowpoly/whatif.txt` is a 36-story music-industry bank (streaming pay, "exposure", the car
test, the loudness war, "make it pop", `mix_final_FINAL`, plugins and gear, bought followers, guaranteed streams,
pre-saves, snippets, type beats, the algorithm, sample clearance, ghost producers...); the general stories are retired to
`whatif_general.txt` (kept, not drawn). New in the renderer: a **counter** rule (a billboard in the square counting up
money/streams/followers with a pile of coins, cash or phones in front, turning red with the `end:` words at the
payoff; shots square on to it), music props made of primitives (coins, cash, vinyl, speakers, guitars, phones,
headphones, software boxes, a RECORDS label tower, a bedroom-studio desk via `set: studio`), `clone crowd`, the hero
in headphones with a `slump` pose, a **flip** (`flip: shrink|gone`: what the rule built shrinks away on the payoff,
slide-whistle), and a **hush** (0.4 s before the payoff the song stops on a record scratch and the label clears).
Coins clink, counter steps "cha-ching". `say_payoff:` spells out numbers for the narrator. On-screen money is real
($0.004 a stream; tests/test_town.py checks it). Research: [[research/what-if-town]] §7.

Since 2026-12-01 `studio/town_video.py` (nightly `VISUAL['lowpoly']`), drawn by `studio/lowpoly/town.py` (Blender
Workbench on the CPU). A story (`studio/lowpoly/whatif.txt`, 36 of them) is a premise, a **rule**, 3-5 step labels with
the rule's value after each, and a payoff line. Rules: `grow` (car, person, tree, house; people run), `clone` (person,
car; roofs at the end), `float` (gravity off for people, cars, trees, houses; everything falls back at the payoff),
`flood`, `snow` (a level in metres; people swim), `rain` (car, house, tree, person onto a mound), `stack` (houses on
houses up to the clouds), `vanish` (cars, trees, houses, people). The town: Kenney CC0 city/suburban/roads/cars kits
in their own colours (TEXTURE mode), roofs recoloured five ways and the commercial kit's grey walls four pastels, the
kit's blocky characters at toy scale (~2.2 m, readable on a phone) posed by hand (walk, run, shock, cheer, swim), an
open square in the middle, the whole town on a slab with earth sides; sky gradient, outlines, cavity, depth of field,
**projected sun shadows** (the ground drawn once from above in flat light; a darkened, blue-tinted copy textures one
mesh rebuilt each frame from every caster's outline projected along the sun: ~0.1 s a frame where Workbench's own
shadows cost ~1.5 s), faceted water (waves) and snow (drifts) surfaces, polish bloom. Timeline (2026-12-02): the
premise at the top from frame 0 to the end (Montserrat 66, y ~320); the **first step lands on the first beat after
0.33 s**, inside an opening shot that is already moving at frame 0 (a swing and settle down a clear diagonal, close on
the subject), so the rule is acted out from the first second; each later step on a beat (>= 1.25 s apart) with its
label in a pill at y ~1270, a cut with a **whip pan** (6 frames, motion-blurred in compositing) and a **punch-in**
(14 % lens, decaying); shots: low/street down the open diagonals, `close` (near the ground, three-quarter), `face` (the
hero's reaction, from in front), three-quarter, top; the payoff (>= 2.6 s from the end) pulls back with the yellow
payoff pill. **Sound design** (`studio/lowpoly/sfx.py`, synthesised, no samples): a whoosh peaking on each cut, a pop
on each label, the rule's sound on each step (grow: stretch, flood: splash, snow: poof, float: lift), a thud per
landing (rain, stack, the float payoff), small pops for pop-ins and vanishings, a low boom on the payoff; the song
ducks 5 dB around them. town.py writes `events.json` (cuts, whips, landings, pop-ins) for it. `CQ_TOWN_SFX=0` turns
it off. A clip too short for every step keeps the first and last. Camera shots are checked with ray casts (no shot
opens on a wall); a walker or car between the lens and the subject is hidden. Knobs: story, light (day, golden, dusk: sky, grade and sun), intro (**town** 1 : **none** 2, a 2026-12-10 trial, Dylan: "what if town should probably try in this town intros"): `intro: town` cold-opens on a big centred "in this town…" card over the opening second, then cross-fades it out as the premise rises to the top and the step pills begin; the narrator opens on "in this town… " + the premise (the 4.6 s re-speak cap allows for the longer lead). `intro: none` is the old look — the premise up whole from frame 0. voice (**always on** since 2026-12-02, Dylan: "what if town should have the voice over"; nightly.yaml retires `voice: off` stock): studio/voice.py (Kokoro af_heart) reads the premise from 0.1 s over the first steps, a short line on each step where it fits before the next one (a story's `say:` line, else its label when it reads aloud well), and the payoff line; the voice gets phone-speaker EQ (90 Hz high-pass, +3 dB at 3 kHz, 3:1 compression) and a measured gain into a limiter towards -9.5 LUFS (loudnorm stopped speech near -14.5 under its true-peak ceiling), the song ducks 10 dB under it (singer muted from the stems), the effects 8 dB; `voice: ai narration` on the caption. Expressions: every character carries decals on its head (wide eyes and an O mouth for shock and swimming, a grin for cheering), shown by its pose. Hook framing: over the hero's shoulder at the falling/growing thing, or three-quarter on the hero when it happens where they stand, low so the town (not the plaza floor) is behind; the rule is already under way at frame 0 (water at 0.13 m and rising, snow falling, the thing straining). The payoff pull-back stops at about 10 m + the subject's size so the consequence fills the frame; the ring round the square is mostly houses. Length: nightly gives the style only `tight` (10-20 s), the renderer caps a
stretch at 18 s. The post's caption opens on the premise (`plan.caption`, src/cli.py `TEXT_CARD_STYLES`). Runs on the
bpy studio.yml installs (4.x on Python 3.11) and on 5.x; `.github/workflows/town-check.yml` renders sheets and a
video on 4.x on every push to a branch that touches the renderer. `CQ_TOWN=classic` forces, and any failure falls
back to, the old renderer below. Review and research: [[research/what-if-town]].

Classic (`studio/lowpoly_video.py`, the fallback): a "what if" story told in big words on the beat over a blocky low-poly town (Blender Workbench, CC0 Kenney kits; stories in studio/lowpoly/stories.txt). Knobs: story, caption, pace, **voice** (2026-11-27, on 3 : off 1): the story is read by one fixed Kokoro voice (studio/voice.py), caption chunks land on the spoken words, shots last at least their narration, the song is ducked ~12 dB under the speech and the singer is swapped for the Drums+Bass+Other stems while she talks; the caption ends in `voice: ai narration` (Meta's label rule). If the voice is unavailable the clip renders on the beat grid with `voice: off`, never failing the job. Playbook: [[narration]]. Since 2026-11-28 the first shot's words sit whole at the top (Montserrat 60, y ~290) while it plays, so the cover asks the question (the posted covers said only "WHAT IF"), and the picture moves from frame 0: an 8 % push through the first shot, a 3.5 % punch on every kick. Every story opens on "what if".

## toon (rubberhose.radio)
`studio/toon_video.py`: pre-1931 cartoons (footage theme `toons`, no Steamboat Willie, Barnacle Bill, Fiddlesticks, Accordion Joe) cut on the beat with a wash (bw, cream, pop, ink), punch, stutter, frame (tv or full; `fit` off 2026-11-28) and a caption (sung words, or our line; the line holds the top until the first sung word, so frame 0 always has words; `none` off 2026-11-28). Clip choice is vintage_video's Plan, but since 2026-11-28 every second the account has shown (CQ_USED, film time: a film's clips share its key) counts as unusable and an opener with no drawing in it (Canny edges < 4 %) is refused: the old Plan opened every video on one of the same three shots, two of five posted videos on a blank frame. `campaigns/toon_edits/shown.json` holds those three. Knobs: pace, punch, stutter, wash, frame, caption. **2026-12-08, frame `card`** (4 in 6): the whole 4:3 drawing, 1000 x 750 in a black rule on cream paper (or the pop colour, changing on each cut), the sung word under it; `full` (1 in 6) fills the phone but shows 42% of the drawing's width.

## zoom (zoom.into.art)
`studio/zoom_video.py`: a CC0 museum work (studio/art.py) on a wall, then a dive into one detail (a small face, else the busiest patch) on a bar line or beat 1-2.2 s in (2026-11-28; it was the first bar after 30 % of the clip, ~6 s of a still print), a second detail with `tour=two`, a pull-out at the end for the loop. The hook says where to look and is true of the picture. A work the account has shown (CQ_USED, or any earlier zoom video in recipes.json) is never shown again. Knobs: work, dive, mark, wall, tour, hook, **build** (2026-12-02, own dice, [[research/satisfying-artsy]]): none, or tiles: the work starts as 20 scattered pieces (4 x 5, 5 x 4 on a wide one) that snap home one after another with a small overshoot and a white edge, farthest from the detail first and the piece holding the detail last, ~2 s; a white flash round the work when it is whole, the gilt frame only then, and the dive on the first beat 0.3 s later (by 3.2 s).

**artplay** (`studio/artplay_video.py`, zoom.into.art, 2026-12-08; Dylan: "I really like this zoom into art puzzle kind of thing ... revealing the painting ... putting multiple paintings together ... changing the style"). Knob `play`: **reveal** (colour blocks that double their detail every two beats, six levels, the name last), **puzzle** (35 pieces snap in one at a time, the middle last), **restyle** (the painting as pixel art, halftone dots, a mosaic, cut paper, a pencil sketch, then itself; all drawn in code), **swap** (two paintings hang together and trade colours on the drop: Lab mean and spread). A gilt frame on a dark wall, the hook on top, `? ? ?` on the plate until the name. Picks works with many colours first (`colour()`: a sepia print scores about 6, an oil 20-40), upright ones for one picture and wide ones for `swap`. Never a work the page has shown.

## Added 2026-12-10 from Dylan's references (docs/brain/research/ascii.md, fifth pass)

- **illusion `ask: dare`** (rotation.illusions, cloud and shadow kinds, 3 in 6 of them): "REVERSE THE SPIN" in tall capitals and `Level: Easy / Hard / Extreme` instead of a question. `level` is a knob and it is real: beats a turn (`LEVELS` 16 / 8 / 4), and a faster turn is harder to flip. The shape stands on five circles of dots that turn with it. After the dare the video still shows each reading in turn, as before.
- **tests8 `test: code`** (8bit.tests, weight 6 beside tap's 8): TYPE THE CODE. A keypad and a code; level 1 four digits, each key lit on its beat; level 2 five digits hidden before you start (the empty slot blinks on the beat, the digit shows after it); level 3 eight digits at two a beat. `KEYS n / 17`, then DID YOU GET IN?
- **notes `set: poster`** (the four text pages, **weight 0: off**): the same thought cut at its heaviest word (`heavy()`): the words before it small, the word itself in capitals as wide as the column, the rest in small spaced capitals. Still one still card on the page's own gradient. Off until Dylan says so (2026-12-01: these pages stay the plain card).

## nycfeel (nyc.daily.aesthetic's only style; live 2026-12-16, experiment, 2 a night; eight formats since 2026-12-17)

Fourth to sixth passes (2026-12-16/17, "old GTA", variety and walking, then places, blockers, live interiors and five
new scenes): New York as a 2002 PS2 open-world game. The review and its checklist are in [[reviews/2026-12-16-nycfeel]]
("Pass 4", "Pass 5", "Pass 6").

`studio/nycfeel_video.py`, Blender scenes in `studio/planet/nycgta.py`, textures in `studio/planet/ps2tex.py` (numpy/PIL,
no Blender: `python studio/planet/ps2tex.py /tmp/t.png` draws a sheet of them), people in `studio/planet/peds/`.
- **How it is drawn**: every material is an unlit Cycles emission: texture x a colour baked per vertex from the lamps,
  shop windows and sky (the PS2's pre-lit vertex colours; big faces are split into ~2-3 m cells so the pools land) x a
  per-object light for things that move (`obj.color`, from the same lamps where they stand). The texture's alpha is a
  self-lit mask (lit rooms, signs, lenses). Fog by camera distance mixes into the haze colour (the draw distance). Two
  samples at 360 x 640 (a PS2 frame's pixel density), no bounces, so a frame is clean and takes ~1-2 s on two cores.
  Each picture is held for two frames (15 a second).
- **The PS2 pass** (in the video script, from the per-frame JSON Blender writes): star coronas on every lamp,
  headlight, tail light, signal and subway globe, occlusion-tested by ray casts, fading in the fog. Vertical streaks
  where their mirror images land on the wet street. Light trails (a third of the last picture stays). A colour filter
  (night blue-magenta, dusk San Andreas brown), 3x nearest upscale with a slight blur. Then the HUD: a round radar that
  turns with the camera (the scene's street lines and a few blips), a clock, a money counter, a bar, and the area's
  name fading in at each cut, in our own fonts (Barlow Condensed, Fraunces Italic). Nothing of Rockstar's (no logos, no
  Pricedown, no wanted stars).
- **The city kit**: `street_grid` lays an avenue or a side street with cross streets. Buildings are end to end
  (`building`: tenement, prewar, office, low, brownstone). Each has storefronts recessed behind pilasters, sign bands,
  gate housings and awnings with depth; a belt course; whole-bay facade tiles (4 x 4 windows, each different); AC units;
  fire escapes (grate landings, rails, stairs, a drop ladder); a cornice on brackets; parapets; setbacks; and on the roof
  bulkheads, chimneys, water towers on legs and billboards. Brownstones get stoops with railings and door hoods. Corners
  turn the corner, and the cross streets get their own buildings. The street furniture is cobra-head lamps, mast-arm
  signals, street blades, crosswalks, manholes, hydrants, news boxes, baskets, trash bags, tree pits with crossed leaf
  cards, subway entrances (stairs, railings, green globes), sidewalk sheds with bills and bulbs, steam stacks and hot
  dog carts. Vehicles are profile-extruded sedans and cabs (arches, greenhouse, bumpers, mirrors, roof sign), a box truck
  and a bus, with blob shadows and headlight pools. The el (riveted columns, braces, plate girders, deck of ties, rails)
  and subway cars (fluted sides, door pairs, lit windows, ends with the bullet) are built the same way, and so is the
  car interior, whose windows are cut out.
- **People**: 12 MakeHuman (CC0) bodies baked by `peds_bake.py` (macro targets, 19-bone rig from the default skeleton's
  weights, ~2,300 tris): suit, hoodie, old lady, officer (no insignia), vendor, jogger, girl, puffer, trench, tee,
  worker, student. Clothes, faces and hair are painted into the mesh's own UV layout; hair and coats use MakeHuman's
  helpers. `Ped` poses: walk cycle, idle sway, phone to the ear, wave, dance (on the beat), sit. Credits:
  `studio/planet/peds/CREDITS.md`.
- **Scenes** (18, each with one or more shots): `avenue` (chase / cctv / corner), `plaza` (a lit midtown plaza
  with giant screens: cctv / corner / walk), `bridge` (walk / still), `roof` (two on the parapet talking and drinking,
  pan), `park` (lamp pools, the skyline's glow: track / walk), `chinatown` (walk / track), `bodega` (walk / track /
  corner), `counter` (inside the bodega: two / cctv), `stoop` (neighbours, dominoes: track / corner), `pizza` (two /
  cctv), `laundromat` (cctv / track), `diner` (booth / track), `el` (walk / track / corner), `court` (a pickup game
  under the el: courtside / cctv), `block` (party / cctv / track), `boardwalk` (Coney-style: walk / still / track),
  `train` (window), `platform` (arrive / track). `pick_shots` never puts the same kind of camera (`FAMILY`) twice in a
  row and uses walk-behind at most twice. Summer scenes (block, court, boardwalk, stoop) sit out the snow (`SEASON`).
- **Places agree with the line**: each shot has a borough (`boro`) and its area card, street blades, el bullet and
  station come from it (`HOODS`, `SCENE_AREAS`, `ANYWHERE`, `STATIONS`; nycgta `AVENUES`, `SIDES`, `ELS`, `STATIONS`).
- **Camera check** (`studio/planet/camcheck.py`, pure Python): rays from each shot's camera at 5 moments; a pole,
  car, sign or wall in front of the lens (or before the subject) re-rolls the layout, up to `CQ_NYC_TRIES` (4).
- **Errands and idle life**: `Errand` walks someone from stop to stop (short first and last steps, a turn on the spot
  in two small steps, an act at each stop: reach, pay, pour); `Ped.breathe`, `look`, `gesture`, `sit_social` (talk /
  listen / drink / lean back), `hold` (a can or a peel in the hand). Interiors see the street through their windows
  (`outside`).
- **Walk**: `Ped.walk(u)` plants the stance foot (the swing sized to each body's own hip height) (the hip sweeps back at body speed), bends the knee through the
  swing, bobs and sways the pelvis, counter-rotates the chest, and swings the arms with the elbows. `Ped.gait()` gives
  each person their own stride, cadence and arm swing; `Walker` walks polylines (corners, crossings). Also `idle`
  (weight shifts), `talk`, `sit`, `phone`, `wave`, `dance`; `street_life` puts talkers, corner waiters, crossers and
  stoop sitters about.
- Knobs: `lead` (the first scene, any of the 13) is the subject nightly freshens (`SUBJECT`), so the page doesn't
  open on the same place twice in 3 nights; `borough` (one that has the lead) picks the pool the other scenes come
  from (4-6 shots, 16-24 s of whole bars); `time` (rain, clear, dusk, snow, morning, or mixed = dusk into a wet night
  shot by shot) lights each shot, sets its grade and the HUD clock, and adds rain streaks or falling snow on snowy
  ground; `line` is the trend's yellow pixel-font line, drawn from the borough's and the time's bank (at a quarter of
  the height, under the HUD clock).
- **Pass 7, the engine (2026-12-17; [[reviews/2026-12-17-nycfeel-engine]])**. Dylan: "these variants are very similar ...
  this whole thing needs to be improved so the long term can remain strong." A video is now one of eight structures
  (knob `format`, nightly's SUBJECT, so two posts running differ): `montage` (above, kept), `oneplace` (one corner,
  three later moments dissolving dusk -> night -> rain/snow/blackout, the camera creeping all video, the clock spinning
  between), `seasons` (the same corner in April, July, October, December: month card, cast dressed for each, Halloween
  pumpkins, Christmas bulbs, snow), `route` (one take, no cuts, a waypoint counting down), `mission` (our own title
  card, objective, three shots of a small job, an end card; `MISSIONS`), `cutscene` (2-3 angles of the same layout,
  letterboxed, two speakers' subtitles; `CUTSCENES`), `pov` (first person, a slice / coffee / phone in hand, then the
  el's window or the platform), `map` (full-screen map of the neighbourhood with its street names, zooming and diving
  from 70 m to the street). Each has its HUD (`HUDS`: full, minimal, none, letterbox) and caption families (`CAPTIONS`:
  feel, place, time, year, train with the line's bullet, pov, mission).
  - **Neighbourhoods**: `studio/nycfeel_places.py` (40 real ones, every borough): building kinds, avenues, side and
    cross streets, stations with their real lines, the el where one runs, shop words in the local language (Spanish,
    Polish, Russian, Greek: Cyrillic and Greek signs fall back to Liberation Sans), parks, and which scenes are true
    there. nycgta reads it from the plan (`hood()`, `kinds()`, `shops()`, `el_line`, the station's `bullet`).
    tests/test_nycfeel_places.py holds it to the MTA map.
  - **Events** (knob `event`): none, firstsnow, heatwave (hydrants open, tees), blackout (no lamps, rooms, signs or
    signals; torches on people), rushhour (wet dusk, crowds), empty (4am), halloween, xmas, nye (fireworks on the beat
    over the sky). nycgta: `TIMES['rush'|'blackout']`, `decorate()`, `cast()` (wardrobe by `season`), `crowd()`.
  - **Blender plan fields** (per segment): `hood`, `event`, `season`, `crowd`, `layout` (segments sharing it are the
    same street: same dice, textures redrawn), `toff` (world time), `cam0`/`camk` (one slow camera move across
    segments), `pov` + `item` (`PovCam`, `held`), `dive` (seconds of the map dive), `pre` (seconds filmed before the
    cut as x%05d for a dissolve), `bullet`. Bodega interiors vary (walls, floor, light, name, counter sign, cat, coffee
    machine, plexiglass in the Bronx at night); shelves are painted cans, bottles, bags and boxes.
  - **No repeats**: each video records `footage: ["nycfeel|date|format|hood|event|lead"]` (studio/used.py); the
    renderer leaves out neighbourhoods the page showed in 6 days, the same format + neighbourhood + event inside 14,
    and (montage) a lead from the last 3. nycfeel is in nightly's SHOWS_FOOTAGE, so the night's two render one after
    the other and see each other. Coverage: `python studio/nycfeel_video.py --coverage`, also at the end of
    studio/EXPERIMENTS.md.
  - **Go-live**: `LIVE = ['montage']` in nycfeel_video.py until Dylan approves; then `LIVE = list(FORMATS)`.
    `CQ_NYC_FORMATS=all CQ_KNOBS='{"format":"mission","mission":"cheese","hood":"bushwick"}'` draws one for a sample.
    Old clips (no `format` knob) are retired by nightly.yaml `require: [format]`.
  - Render cost on two cores (2026-12-17, 360 x 640, 2 samples): 80-115 s for an 18 s mission or cutscene; a oneplace
    with dissolves renders ~10% more frames.
- **Motion capture (pass 8, 2026-12-17)**: people walk, stand, talk and dance with recorded CMU motion. The clips are
  baked by `studio/planet/mocap.py BVH_DIR` into `studio/planet/peds/anim/` (credits there) and fitted to each body
  by nycgta `fit` (trunk rotations copied, limbs direction-matched, the stride measured on the body's own feet).
  `Ped.walk(u)` plays the ped's walk clip by gait cycles, so a Walker or Errand moving at stride x cadence keeps the
  planted foot still. `CQ_NYC_MOCAP=0` switches back to the procedural motion. Debug lineups: `LMODE=idle:idle_still`
  with the `lineup` scene.
- Contact sheet with chosen shots: `CQ_WINDOW=30,75 CQ_NYC_SHOTS=avenue:chase:dusk,plaza:corner:clear,chinatown:walk:rain,bodega:track:snow python studio/nycfeel_video.py studio/songs/talk 21 /tmp/s.png --frames 50,170,290,410` (scene:shot:time, a shot every ~118 frames).
- Uses bpy APIs that are the same in 4.x (Actions) and 5.x (here). The view is Standard with no look, so colours are what
  the textures say.

## escalate (what.if.town, and `set: band` for close__quarters; built 2026-12-16, no target until Dylan has seen the samples)
`studio/escalate_video.py` + `studio/planet/escalate.py`. After a reel Dylan sent as "the good standard of how much going
on and quality for @what.if.town" ("What if you were 1 trillion times heavier?", 48.4 s, 47K likes), measured frame by
frame: a stylised person on a bench in a busy low-poly New York street; the question in a big serif over the lower
middle at 0 s; from ~2 s a HUD mid-left (small spaced capitals saying what is measured, a huge serif counter climbing
all the time, the target under it); one italic serif sentence at the bottom per stage, each a real comparison and a
bigger physical reaction of the world; a new stage every 5-8 s; the camera never still; a fade to white.
- **Ours**: one question, a counter on a log scale through 5-7 stages, each stage cut on a bar line with its own set
  piece and a one-sentence caption. The counter is exactly the stage's number at its cut and climbs log-linearly
  between cuts; a story that grows "every bar" (`per_bar`) is exactly x factor at every bar line.
- **Stories** (`STORIES`, knob `story`, the freshness subject): `streams` (1 billion streams in a day; PAID OUT at
  $0.004 a stream; ends "$4 million. Most of it goes to whoever owns the master."), `speaker` (10 billion times louder:
  94 dB + 10 log10(power) up to 194 dB, the loudest sound air can carry), `loud` (twice as loud every bar: +10 dB a bar
  from 100 dB to 190 and on towards 194, white-out), `tempo` (10 times faster every bar: computed from the song's own
  tempo: hits blur into a hum at ~20 a second, the kick becomes a named note, past 20 kHz nobody can hear it),
  `crowd` (every listener on your street: Bowery Ballroom 575, Terminal 5 3,000, the Garden ~20,000, MetLife 82,500,
  Times Square on New Year's Eve ~1 million). The sources of every figure are in a comment over `STORIES`;
  tests/test_escalate.py checks the dB, dollar and note arithmetic.
- **Set pieces** (cumulative; studio/planet/escalate.py): nod, dance, spin, ears, still, crowd (people walk in and fill
  the plaza and the street), phones (lit screens), cash (banknotes fall and lie), windows (dusk, every kit window lit and
  pulsing on the kick), confetti, stop (traffic stops), alarm (parked cars jump on the kick, lights flash), shatter
  (shop glass bursts into shards that land), blown (people thrown back from the speaker, trees lean, leaves fly), shock
  (a glowing ring off the speaker every beat, camera shake), flash (host: white-out with the counter still on, in ink).
- **The street**: built once per video (~2 s; every primitive is one shared mesh made with bmesh, no bpy.ops: thousands
  of dressed sprouts would otherwise take minutes): a two-way avenue with lane lines, crosswalks and two cross streets,
  brick sidewalks and kerbs, the CC0 Kenney commercial buildings (each tinted brick, sandstone, cream or sage by its
  object random, windows masked out so they can glow), skyscrapers behind, shop fronts with glass, awnings and signs,
  autumn trees, lamp posts, Kenney traffic lights, hydrants, benches, a plaza with planters, a food cart, a kiosk, a
  bike rack and pigeons; 16 cars in four lanes (cabs first) and six parked; 34 pedestrians (kit.Sprout dressed by
  gig.outfit). The hero is a sprout in a red hoodie and a beanie on a bench beside a PA cabinet whose cones pump on the
  kick; `set: band` puts the band (BAND colours, instruments, their fits, as in gig.py) on a riser there instead.
- **Shots** (each stage its own move, never still): open (high over the plaza coming down to the hero, under the
  question), hero, wide, street (down the avenue, long lens), shops, crane, top, low, pull (the payoff).
- **Type**: Fraunces (OFL; `fonts/Fraunces-Italic.ttf` added with the same `OFL-Fraunces.txt`): the question at opsz 144
  weight 520, 96 px; the label and target in spaced capitals at opsz 9; the counter at opsz 144 weight 380, up to
  188 px, shrunk to 920 px wide; the caption italic 56 px in two balanced rows at y ~1350; soft drop shadow; the credit
  (title · artist) small at y 1500.
- **Sound**: the song (beat.audio_clip) with studio/lowpoly/sfx.py's whoosh into each stage, a thud under the physical
  ones (alarm, shatter, blown, shock, stop, cash) and a boom on the payoff; the song ducks 4 dB round them.
- **Picture**: Cycles 360 x 640, 5 samples + OpenImageDenoise, 2 bounces, no light tree, persistent data, depth of
  field on the hero, scaled up with Lanczos and an unsharp mask, a light grade (knob `grade`: day, gold) and a vignette.
  15 pictures a second, each held two frames. Measured on two cores (2026-12-16, Talk): 3.9 s a picture for the
  streams sample (3,700 objects with its crowd and cash; 265 pictures), 4.65 s for the band sample (with its crowd of
  50; 307 pictures), 3.5 s without a crowd; the 3 s target is not met. Both samples took 47 minutes together. Same
  frame twice costs ~4.4 s against ~6-8 s when everything moves at 4,400 objects: the per-frame sync of moving objects
  is a large share. `CQ_ESC_SAMPLES` sets samples (4 saves ~20%).
- `set: band` is only drawn when forced (weight 0), because the band's own characters belong only on @close__quarters
  and @dylancantor23 (CLAUDE.md). Captions: campaigns/lowpoly_stories/captions/escalate.txt and
  campaigns/cq_band/captions/escalate.txt. Registered in nightly (VISUAL, SUBJECT `story`, WHOLE), the dashboard's WHAT
  and test_opener's ASKED (the question is frame 0). Samples on talk: streams (what.if.town) and loud (band).
- Not yet as rich as the reference: see the honest list in log.md's entry for this day.

## planet (live on what.if.town since 2026-12-15, 1 a night)
**Since 2026-12-16 the story visits all four worlds** (Dylan: "show all the planets, not just the one"): grid ~2.6 s, then
for each world fly 0.5 / orbit ~1.2 / ground ~2.1 / home ~1.3 s, the picked world first, then night with all four; every cut on
a beat; ~25 s. The table below is one world's visit.
`studio/planet_video.py` + `studio/planet/world.py` + `studio/planet/kit.py`, for what.if.town (trial, **paused** in
nightly.yaml until Dylan passes a sample). After an @miniworldsim reel he sent (2026-12-14). The first cut (Workbench,
flat-shaded primitives, one planet turning under three lines) he threw out the same day: "not NEARLY on par with the
videos that go viral", "not enough scenes or things actually going on". Rebuilt on **Cycles** as a six-shot story, every
cut on a beat:
| shot | what happens | length |
|---|---|---|
| grid | "choose a planet": four worlds in a 2 x 2, numbered, turning, sprouts hopping round them; a yellow cursor steps from world to world on the beat | ~2.4 s |
| fly | the cursor stops, the camera goes to that world | 0.6 s |
| orbit | "planet 0N" up close, its home facing us, then a line about the place | ~2.3 s |
| ground | on the surface, the other three worlds in the sky, and **that world's own scenario** (below) | ~3 s |
| home | inside **that world's own room**: its bricks, hearth and table (below); sprouts nod on the couch and hop on the rug | ~3 s |
| night | back out at night, every world's lanterns lit, the camera pulling back to all four; the closing line in yellow | ~3 s |
**Every world has its own scenario and room** (`studio/planet/scenes.py`; Dylan, 2026-12-15: "those choose your planets need
to have scenarios and scenes for each planet"):
| world | on the ground | at home |
|---|---|---|
| snow | a snowman goes up (it gets a sprout of its own), a sled runs past in front, flakes fall; dusk | the igloo: fireplace, a cake with a candle |
| forest | a campfire at night, they hop round it in turn, fireflies | the cabin: fireplace, soup |
| desert | the oasis in full sun: a pool, a parasol, a rubber duck | the pyramid: two torches, a heap of gold |
| lava | marshmallows on sticks round a lava vent in the dark, embers rise | the cave: glowing crystals, a tower of s'mores |
| candy | gumdrops are trampolines: one big bounce each in turn, the gumdrop gives | the gingerbread house: a cupcake taller than they are |
| ocean | a beach ball goes round the ring, one pass a beat, the catcher jumps | the lighthouse: a goldfish in a bowl |
Each scenario is a class with `pose(i, u, hop, beat, kick)` and its own light (three are in the sun and get a day sky and
block clouds from the host; three are dusk or night). The ground and home lines are per world too and say what is drawn.
**The kit** (`kit.py`): every surface is a procedural Cycles material (noise through a colour ramp with the same noise as
relief; a sea below a wobbling latitude; bricks round a ball by its UVs; planks; lava that glows), every shape a smoothed
or bevelled primitive. **The sprout** is the cast: a bean taller than wide, a pale belly, big eyes with pupils that look
and lids that blink every ~3 s, a mouth, feet, hands (one waves on a hop), a two-leaf sprout on its head that whips on
landings; squash and stretch about the feet. Worlds (`world`, the freshness subject): snow (igloo), forest (cabin),
desert (pyramid), lava (volcano), candy (gingerbread house), ocean (lighthouse); each has its skin, ground, wall and
lantern colours in `SKIN` and its small things in `scatter`. Lights: a sun and a violet rim in space, a low orange sun
and the fire on the ground, the fire and a lamp at home, a dim blue sun and lanterns at night. The fire's light and
flames flicker and jump on the kick.
**The picture**: 270 x 480, 8 samples with the denoiser, 2 bounces, 15 pictures a second each held two frames, sky left
transparent; the host lays it over a nebula and twinkling stars, cuts it to 32 levels a channel with an ordered dither
and scales it up 4x with hard pixels; words are set in the same pixels (numbers and cursor from the world positions
Blender writes to meta.json). About 3 to 6 s a picture on two cores (a 15 s video is 225 pictures: ~15 min here,
about half that on a 4-core runner). `CQ_PLANET_SAMPLES` changes the samples. Under 12.5 s or with no `bpy`: exits 3.
Knob `sky` (violet, teal, dusk). `plan.caption` is the orbit line. Captions captions/planet.txt.

## sides ("pick a side"; rebuilt and live on 15 pages 2026-12-16)
`studio/sides_video.py` + one picture a page in `studio/sideskins/`. A game played with the song: two halves; each is
lit and moves only while its own part (left the drums, right the bass) is the one being heard; the parts trade faster
and faster; everything freezes for a 3-2-1; everything goes; and one member, white, never stopped. The first cut
(2026-12-15: a 3D crowd over the master, lights flashing on stems) was turned down: "it just wasn't the right sound".
- **The reference, measured** (a friend's reel, 27.7 s, 114 K likes, 12.8 K shares; frame by frame in Chrome): the
  page of `breakdown` with a row DRUMS + waveform (left) / waveform + BASS (right), each grey when its part is out; a
  rave from behind the DJ, the crowd in two colours, a half lit only when its part plays. 0.3 s "pick a side, only move
  when it lights up" (both) -> 2.2 s left only, the drums -> 6.9 s right only, the bass -> 11.5 s switch every two
  beats, the caption's second row is LEFT / RIGHT in that side's colour -> 14.5 s every beat -> 16.6 s both dark, a
  big 3 2 1, "nobody move" -> 19 s everybody, confetti -> 21.8 s an arrow at the one guy who never stopped ->
  25.4 s "did you catch him during the countdown?". The top comments are all about that guy: he is why it is watched twice.
- **Ours**: the same order in bars of the song (1 both, 2 left, 2 right, 2 trading by two beats, 1 by the beat, 1 freeze,
  4 everybody; 13 bars, 25.6 s on Talk), every switch on a beat. **The sound is the game**: the master where both
  play, the full-quality drums stem alone, the bass stem alone with its overtones (as in `breakdown`), the voice and
  the rest in the freeze, 12 ms ramps. A side hops on its own part's hits and only while it is heard; the moment it
  goes dark it is on the ground. The white one hops on every beat from first frame to last. Our own sentences
  (`SCRIPTS`: `go`, `choose`), short commands to the viewer; a skin may reword rows (`SAYS`).
- **One game, many hands** (`skin`): `sprouts` is the band's page, the 3D show of `breakdown` split in two
  (`studio/planet/gig.py` `split`: a wall and three lamps a side, the crowd tinted by side with an aisle, one glowing
  white sprout; 720 x 540 in the panel, needs Blender). The drawn skins are one file each, with their own page
  (`THEME`: type, paper, ink, palettes) so that two accounts' videos do not share a template:
  - `balls` (physics_sims): Two boxes of balls at rest.
  - `bars` (algo_races): The page's race, four sorting algorithms on the same shuffled numbers, two lanes a side.
  - `cinema` (ascii_cinema): A night sky set in letters the way the page sets its pictures: 77 x 31 cells of 14 x 26, a colour a letter, a soft glow, the page's HUD line on top.
  - `daw` (cq_producer): The producer's session, split in two: a DRUMS track and a BASS track, each a header (name, M, S, meter), its clip under the playhead and a bank of met.
  - `dish` (petri_dish): One dish, two colonies.
  - `dots` (illusions): two crowds of the page's own dot shapes, each on its ring of dots, drawn flat (every dot one size, no perspective, so which way they turn is up to you.
  - `earth` (earth_data): The planet as two globes, the western half and the eastern half, the land from the account's own map (Natural Earth).
  - `fretboard` (cq_producer): The player's view, close up: a practice pad and a hi-hat on the left (sticks coming in from your hands), a bass neck on the right (a fingertip on a fr.
  - `glitch` (glitch_archive): two walls of big blocks, each a broken frame drawn here in code (no footage: colour noise, a few plain shapes, pixel-sorted drips), put together the w.
  - `jam` (cq_band): A garage jam seen from the ceiling: a drummer and a bassist facing each other across a round rug, each in a pool of light, three friends on a couch by.
  - `looper` (cq_band): Pedals on a rug, seen from above and cabled up: a beat pedal on the left for the drums, an octave pedal on the right for the bass.
  - `pads` (cq_band): The beat being made on a desk, seen from above: a pad controller on the left whose pads light on the drums' hits, a little bass synth on the right who.
  - `pixels` (pixel_tests): Rows of pixel people, 180 x 135 scaled six times with hard edges: arms up and four pixels off the ground on a hit.
  - `psy` (psy_station): one full-frame kaleidoscope cut down the middle.
  - `rehearsal` (cq_band): The band's rehearsal room seen from the front, one bulb a half: a drum kit on the left, a bass on its stand and an amp on the right.
  - `skyline` (nyc_daily): An avenue at night, looked up from the middle of the road: the West Side on the left, the East Side on the right, a full moon over the far end.
  - `tape` (cq_producer): A 1970s multitrack room: a reel-to-reel machine above a desk with two channel strips, DRUMS on the left and BASS on the right.
  - `terminal` (ascii_art): A crowd typed out: three lines a person, arms up when it jumps (one line up).
  - `tinycode` (tiny_code): Two tiny programs side by side, each in its own editor over its own square, as on the page: six lines of numpy and the sunflower head they draw.
  - `vhs` (nostalgia): A room nobody is in, on a tape: two racks of old television sets either side of a doorway. A rack plays only on its part: its tube lights come on, its.
  A new skin: copy one, keep to the rules in `studio/sideskins/__init__.py`; `tests/test_sides.py` holds every skin in
  the folder to them (a dark half does not change by a pixel, a lit one moves, the freeze is still but for the white one).
- **Knobs:** `skin` (nightly gives each page only its own: `sides_skins`), `palette` (the skin's own), `egg` (which half
  the white one is in), `script` (the subject), `game`: `parts` (drums against bass) or `filter` (the master through a
  low-pass under 220 Hz against a high-pass over 1.8 kHz, a thin 0.7-1.4 kHz band in the freeze; the hits are kick and
  bass against snare and hats). Skins that draw real instruments (`PLAYED`) play `parts` only.
- Measured on the Talk sample (the `balls` skin): both -11.1 dB, drums alone -13.3, bass alone -14.5, the freeze
  -17.1 (nothing under 200 Hz), everybody -10.8. The drawn skins render in about a minute; the 3D one ~5 s a picture.
- **Live 2026-12-16 on 15 pages**, one a night each, a trial reel where the page has a lane, +1 to each page's
  posts_per_day (Dylan saw all the samples: "These all look great ... I want the accounts to start posting these formats
  today"). The jamming skins (Dylan: "more like jamming or the music creation process") are on the band's two pages.
  Every page runs the same game script: watch for the network reading as one template; the next games are in [[backlog]].

## breakdown (close__quarters; live 2026-12-15, 1 a night, a trial reel like everything on that page)
`studio/breakdown_video.py` + `studio/stage2d.py`. A song taken apart in front of a crowd: the full mix, the drums alone,
the bass alone, the voice alone, everything back. Built after `sides` was turned down, this time from the reference
measured first ([[traps]]: measure a reel before copying it).
- **The reference** (a friend's reel, a house producer, 31 s, 720 x 1280): 81% of the frame under 40 of 255, the scene's
  mean 26; a title top left (artist tiny and spaced above it), a rule, a mode label with a dot (FULL MIX / BEAT /
  BASS) in the mode's colour; the scene letterboxed between 22% and 65% of the height in pixel line art (a DJ from
  behind, a crowd to the horizon, a truss, fans of beams, a label on a leader line pointing at what is sounding); a
  two-row caption (white, then the mode's colour); a progress line at 78%. Sound: full mix 0-2.3 s, drums alone to
  9 s, bass alone to 16 s (5-10 kHz falls to -60 dB), full mix to 27 s, an end card. The crowd moves by under a pixel
  at 360 wide, with a period of one beat; the motion you notice is the camera, which moves when the mode changes.
- **The page and the voice are the reference's, for both looks** (2026-12-16, Dylan on the 3D sample: "the text is still
  very AI, base it off of Mackey's text style and format more"). The 3D look (`look: gig`, was `sprouts`) used to fill
  the frame under big condensed capitals ("NOW ONLY THE / BASS"); it now sits in the panel like the line art (720 x 540,
  the camera over the band's shoulders). The captions were two clipped fragments a card ("Now only the bass." / "This
  was under everything."); each is now one sentence said to the viewer over two rows, about what the part does to a
  room ("The hats fill in the gaps / so you never stop moving."), still only what was measured. The label over the
  picture names the part, so no line announces it. Title as wide as the page allows (Talk: 124 px).
- **Ours**: the band from behind (bass, drums, a mic and guitar), the same page. Bars: 1 full, 3 drums, 3 bass, 2 voice
  (only where it plays), 3 full; every cut on a bar line. The camera goes to the player whose part is alone, a tag
  draws in, the crowd answers that part only: a dip on each kick, a sway that flips on each bass note, hands going up
  under the voice, a jump on the kick when everything is back.
- **The sound is the point.** A solo is the full-quality stem itself (44.1 kHz stereo, lifted at most 10 dB towards the
  full mix), never the repo's 22 kHz stems; no full-quality stems, no video. `studio/hifi.py` separates the stretch a
  video uses (plus a second either side) from master.ogg with htdemucs_ft when the video is made: ~2 min on two cores.
  Nothing is stored (the repo is public). The stems are scaled as one to fit the master and refused if what is left
  over is above -18 dB (measured: -24 to -33). In the studio job the separator has its own virtualenv
  (`CQ_SEPARATOR`, `CQ_SEP_MODELS`, weights cached); if it cannot be installed the style makes nothing that night.
- **The analysis** (what `sides` got wrong): a part counts as playing in a stretch only if the stretch is within 5 dB of
  the part's own loud level in the song, four seconds in five are within 9 dB of it, and that loud level is within
  10 dB of the song's loudest stem (`playing`); each part is judged where it is heard alone (`fits`), and the renderer
  takes the stretch nearest nightly's window where the whole cut fits. Ten songs have one; the three instrumentals,
  Notta Problem and Subway Maintenance do not and are skipped. Hits come from the Ableton project where the song has
  one, else from the full-quality stems. The lines say what was measured (`facts`): Talk's kick is on every beat and
  its hats between, so it says so; Won't Be the Same Again's is not, so it does not.
- Measured on the Talk sample: 72% of the frame under 40; crowd flow per frame at 360 wide: drums 0.19 px vertical,
  bass 0.29 px sideways, the last full mix 0.44 px vertical (the reference: 0.07-0.5).
- **Two looks, one sound and one script** (knob `look`; Dylan, 2026-12-15: "let's make sure the style gets varied a
  lot", and he liked the 3D crowd of the first stem video: "it just wasn't the right sound"):
  - `stage`: the page above, the show in pixel line art. 22 s to render a 24 s video on two cores.
  - `sprouts`: the same show in 3D, full frame (`studio/planet/gig.py`, Cycles at 270 x 480, 15 pictures a second, hard
    pixels; the words drawn sharp over it). A band of three sprouts from behind, a crowd of sprouts on a rake, a wall of
    light and two spotlights in the colour of the part being heard, flashing with it; a jump on each kick, a lean
    that flips on each bass note, hands up under the voice; when everything is back the room goes through every part's
    colour, one a kick. ~2-3 s a picture: 12-18 minutes a video on two cores. Without Blender the look is `stage`.
- Knob `order`: which part is heard alone first (drums-bass-vocals, bass-drums-vocals, drums-vocals-bass,
  vocals-drums-bass; 3 : 2 : 1 : 1). The lines follow it ("Start with the bass." / "Now only the drums.").
- Knobs `ask` (the opening question; the freshness subject) and `accent` (ember, mint, coral).

## breakdown, the `sprouts` look, second version (2026-12-16)
`studio/planet/gig.py` + `breakdown_video.py` (`words`, `frame3d`, `spectrum`, `overtones`). After Mackey's and Dylan's
notes on the Talk sample:
- **Dressed**: `gig.outfit` gives every sprout a pick of tee (with or without a stripe), beanie, cap, bucket hat,
  headphones, shades, scarf, glow stick; the band has its own fits. Clothes hang off the part that squashes, so they jump.
- **A room**: PA stacks, a truss of six lamps with visible beams (additive cones, they take turns unless the hit is
  big), monitor wedges, a shiny stage, confetti from the moment everything is back.
- **The wall is a spectrum**: 14 bars, 40 Hz-12 kHz, of the sound as heard, each against its own loud level in the clip;
  in the bass solo only the left bars stand.
- **Sharper**: 540 x 960 (was 270 x 480, posterised), cubic up to 1080, bloom on the lights, the camera aimed higher so
  the top third is sky for the words, a slow push in through each part.
- **Words**: the opening question in Anton capitals as wide as the frame (the hook, whole on frame 0); in a solo "NOW
  ONLY THE" and the part's name huge in its colour, the two lines under it in Figtree, soft shadow, no outlines; a
  strip of the parts along the bottom, filling.
- **Bass**: overtones made from the stem itself so a phone can play it ([[traps]]). Every solo now sits 3 dB under the full mix:
  a part is turned up past its own rare peaks by at most 4 dB and those are rounded off (the bass was 6 dB under).
- Cost: ~6.5 s a picture on two cores, 354 pictures for a 24 s video (~40 min); `CQ_GIG_SAMPLES` still sets samples.
## breakdown, the takes and the rooms (built 2026-12-16; behind a `mix:` until Dylan has seen the samples)
`studio/breakdown_takes.py` (the sound and the words of each take) + `studio/rooms2d.py` (line-art rooms) +
`breakdown_video.py` (`*_take` methods). Dylan: "all of these Mackey styled posts need to be varying and experiment as
well". The page stays Mackey's (artist small and spaced, title, rule, mode label with a dot, the 1080 x 810 panel, the
two-row caption, the progress line); what is done to the song and what the panel shows now vary, and every value is
judged on the experiment board ([[learning]], knobs inside an experiment).
- **`mode`** (equal odds; a take whose parts do not all play in the stretch falls back to `breakdown`, recorded so):
  - `breakdown`: as above.
  - `build`: one part (the `order`'s first), then the second on top, then the rest of the band where it plays, then the
    full mix. Each section is the sum of the full-quality stems heard (lifted as a solo is, bass overtones when the bass
    plays without the kit). Label: what is heard ("DRUMS + BASS").
  - `strip`: the full mix, then without the order's last part ("NO VOCALS", in that part's colour), then the first two,
    then the first alone, then everything back.
  - `filter`: the master through a low-pass that opens 150 Hz -> 18 kHz, then a high-pass that closes 20 Hz -> 2.5 kHz,
    then the full mix at once. Two RBJ biquads (Q 0.54 and 1.3: 24 dB an octave with a DJ-mixer bump), the cutoff moved
    every 256 samples with the state carried. The label shows the cutoff live ("LOW-PASS  390 HZ"); the picture goes
    through the same filter (a blur that clears as the low-pass opens; edges only as the high-pass closes).
  - `room`: four places in a shuffled order, then "AS MIXED": PHONE SPEAKER (mono, nothing under 420 Hz, a 2 kHz bump, a
    little crunch), THROUGH THE WALL (under 210 Hz and a ring of the room), IN THE CAR (lows lifted under 95 Hz, top
    softened, narrow, a short cabin), CLUB SYSTEM (more sub, a 1.7 s room, pushed). Code, no samples. Each place has its
    own picture: a phone on a table, a shut door with the light under it thumping, the car, the stage, then the desk.
    The `look` knob is dropped for this take.
  - `solo`: the order's first part alone for ~10 s, then everything drops in.
  - `swap`: the voice over only the drums, over only the bass, over the rest where it plays, then the record.
- **`look`** (the panel; equal odds): `stage` and `gig` as before; `foamroom`, `garage`, `rooftop` (the 3D rooms of
  `sides`, studio/planet/jam3d.py in batch: the drummer's half lit and playing only while the drums are heard, the
  bassist's only while the bass is, the white one hopping on the beat while the voice is; ~1.5 s a picture, ~8 min a
  video on two cores); `bedroom` (a producer from behind, monitors pumping with the low end, a DAW with a lane a part,
  lit only while heard, the rest muted) and `car` (the road a dash a beat, streetlights, the driver nodding on the kick,
  the head unit's bars and a light a part heard). The band appears only on the two band pages, as before.
- **Words**: three opening questions a take under the breakdown's `ask` keys (so freshness still works), two or three
  versions of every section's line picked by the seed; plain sentences to the viewer, no asks (tests check BAIT).
- **`accent`**: + `sodium`, `dusk`, `ice` (each set now has a colour for the rest of the band).
- **To make it live**: on the `cq_band` breakdown target in `studio/nightly.yaml` delete the `mix:` line; on
  `cq_producer` change it to `mix: {order: {drums-bass-vocals: 1}}`. Samples: Talk, `room` (2D) and `build` in the garage.

## notes pages: the `block` setting (built 2026-12-16, weight 0 until Dylan has seen the samples)
`studio/text_video.py`, knob `set` = `block` (beside `card`, the plain gradient card, and `poster`, off). The thought as
one block: Liberation Sans (Arial's metrics, OFL, in `fonts/`) drawn at 0.675 of its width, rows 1.31 ascenders apart,
every row of two or more words pulled out to both edges by the gaps between words (the ink itself meets the edge),
softened by drawing it small and blowing it up, on one flat colour (`paper`: white, black, or the page's own tint).
Numbers measured off the picture Dylan sent. Our own words, our own colours; no lime green. To turn it on, give `block`
a weight in the `set` pick (one line) and watch `set` in the dashboard.

## oddone (8bit.tests; live 2026-12-15, 2 a night; Dylan saw the sample)
`studio/oddone_video.py`. A lettered and numbered grid (8 x 10) of little things all moving on the song's beat, and one
that breaks the rule: `arrows` (a quarter turn a beat; one turns the other way), `clocks` (one runs backwards), `bars`
(they jump on the beat; one jumps half a beat late). Drawn at 360 x 640 in our pixel font and shown at three times the
size. "FIND IT BEFORE IT LOOPS".
- **The answer is never shown** (Dylan, 2026-12-15: people should watch again and talk about it). The video is cut to
  whole four-beat bars, so the grid ends exactly as it began and the loop has no seam. The answer is in the recipe's
  `plan.answer` for us, never drawn.
- After screenshots Dylan sent (@looppuzzle, @mglitchlab). Those add "comment the square"; **ours has no such line**
  (CLAUDE.md: no engagement bait). Changing that is the operators' call, not a renderer tweak.
- Knobs: `kind` (the subject), `field` (wave, swirl, rows, scatter: the starting angles), `palette`.
- Captions: `campaigns/pixel_tests/captions/oddone.txt` (a style bank beats the campaign's `captions.txt`, which the tests keep).

## lift (rotation.illusions; live 2026-12-15, 1 a night; Dylan saw the sample)
`studio/lift_video.py`. One ball, one straight path on the screen, two shadows (Kersten's ball-in-a-box). When the shadow
stays under the ball it rolls away along the floor; when the shadow keeps to one level line it floats up into the air.
The reading swaps each time the ball is back at its start, where the two shadows agree, so nothing jumps. The ball is
one sprite of one size, placed by the phase of the cycle alone: its pixels are identical in both readings. A floor in
perspective (drawn once), a plain sky. There and back every four beats. After one roll and one float the path is drawn
as a dotted line ("same ball. same path. every time."), then "only the shadow changes."
- From the reel Dylan sent, measured first: ball radius 28 px at 720 wide and constant, path (135, 853) to (552, 568),
  cosine-eased, 75 frames there and back; shadow 87 x 32 px, ~55 of 255 darker; horizon 37% down. Ours is that at 1080.
- Knobs: `palette` (stone, night, mint, rose, paper; the subject), `floor` (checker, grid), `way` (left, right).
- A 360-wide contact sheet shows chevrons on the grid floor: that is the sheet's own downscaling, not the video.

## still (rotation.illusions; live 2026-12-15, 1 a night; Dylan saw the sample)
`studio/still_video.py`. A carousel on mid grey where nothing moves: four of our gallop animals, each frozen in one
stride on its pole, a striped canopy, a floor under each row. Each shape is a body with a thin rim at its back and at
its front; the three swing between a light and a dark colour, the back rim a quarter of a period before the body and
the front rim a quarter after. The eye's motion detectors report travel towards the later band, so the top row "runs"
right, the bottom row left, and the canopy "turns". Neighbours are half a cycle apart. One cycle a beat (9-16.5 frames).
At 40% a fine line appears at each nose and tail (it is never crossed); at 70% "only the colours change."
- Measured against the reel Dylan sent (`traps.md`: measure the reference first): the reel's horse drifts 0.99 px a
  frame by a gradient motion estimate at 720 wide; ours 0.8-0.9, the canopy 1.07, floors ±0.95; no pixel outside the
  drawn shapes changes. `tests/test_still.py` keeps both halves true.
- Knobs: `cast` (horses, hounds, woods, mixed, cats; the subject), `tone` (fair, candy, moss, mono).

## ghost (rotation.illusions; live 2026-12-15, 1 a night, on the trial lane)
`studio/ghost_video.py`. Words hidden in moving noise: readable only while the video plays, plain static in any still.
After a reel Dylan sent (2026-12-15, "a font that AI can't read"), measured first.
- **The reel** (720 wide, ~22 pictures a second): grain of about 2 px; the whole field slides down 2.4 px a picture and
  right 0.5; the grain inside the letters slides up about 1.3; the letters themselves stay put; a single frame is
  uniform.
- **Ours** (1080 wide, 30 a second): 3 px cells on a 360-wide grid, every move a whole cell (never blurred); ground down
  3 px a frame, letters' grain up 1.5, both right 0.6. Coin-flip cells, not clumps: clumped grain leaves a seam on the
  letters' outline in every still (neighbours differed 51% of the time there against 37% elsewhere).
- Four screens of words on beats: a question, the dare to pause, "gone", then **the song's title**. Scripts (knob
  `script`, the subject): read, moves, secret, ghost. `tone`: the two greys' tint.
- Measured on the encoded sample: a still's letters differ from its ground by under 1 of 255; the ground follows its
  move 0.98 and the letters theirs 0.99, and still 0.94 / 0.95 after a 720p re-encode at 1.8 Mbit/s.
- It gets more bits than other styles (CRF 20, up to 14 Mbit/s): a starved encoder smears grain.


## Five "sand garden" formats for the quiet pages (built 2026-12-16, no targets until Dylan has seen the samples)
Dylan: "fourier, earth data live, retro vibes arcade, nostalgia hub, and psychedelic could all experiment with more
formats that could potentially be their new format (the same way digital petri dish started to perform way better with
the sand videos)". Each keeps the page's niche and look, and is one continuous process readable on frame 0, with a
payoff at the end and a seam-free loop (the last 9 frames fade into frame 0, or the clock lands exactly on it). Why each:
[[reviews/2026-12-16-page-formats]]. All in WHOLE (cut to their own beats), in tests/test_opener.py ASKED, each with a
`tests/test_<style>.py` and a caption bank `captions/<style>.txt`.
- **defrag** (`studio/defrag_video.py`, nostalgia.hub.vhs): our own 90s-style window "Defragmenting Drive C" (no product
  name or logo) over a teal desktop; a made-up drive of 1,036 cells, files broken into runs of 1-5 and shuffled; the
  walk goes from the first cell and fetches each wrong cell's right block from further on (a swap, both blocks fly with a
  lift and a shadow, a white flash on landing), the walk's head a red frame. Moves are spread by the beat grid, many at
  the start of each beat. Percent and the segmented bar are counted from the grid. Ends on "Defragmentation is
  complete." with an OK box over the free space, then fades into frame 0. Knobs `look` rainbow (a colour a file: the
  finished drive is a spectrum) 2 : classic (blue / dark blue / white) 1, `files` few/many, `words` line 2 : none 1
  (a mood line at y 280). ~0.05 s a frame.
- **harmo** (`studio/harmo_video.py`, psychedelic.station): a harmonograph. Two rotary (gimbal) pendulums, x and y each
  the sum of two damped sines; the main one swings `SWINGS` = 3 times a beat, the second at `ratio` (1:2, 1:3, 1:1)
  detuned 1.4-2.4 turns over the video so the figure precesses; damping takes it to 15% when the pen rests (1.4 s before
  the end). Thin additive neon lines with a quarter-size glow, ink stepping hue each beat (`palette` acid, neon, sunset,
  ice), the pen flaring on kicks. 2:3, 3:4 and 3:5 were tried and dropped: tangles, not figures. ~0.13 s a frame.
- **track** (`studio/track_video.py`, earth.data.live): one day of the ISS on a turning globe (orthographic, north pole
  tilted 24 degrees toward us, Natural Earth 1:110m land on a 4096 x 2048 texture). A circular orbit at 51.6 degrees,
  92.9 min a lap, the Earth turning once a sidereal day, the plane drifting -5 degrees a day: 15.5 laps, each equator
  crossing ~23.6 degrees west of the last. A lap is a whole number of beats, so each northward crossing is on a beat;
  the track is painted onto the texture (a colour a lap with `ink` rainbow, one colour with single), the orbit ring
  stays fixed in space, the station a glowing dot on it with a line to the ground. Clock "HH h MM min", "lap N of 15.5",
  then "24 hours / 15.5 laps / every lap between 51.6 N and 51.6 S". `palette` night 2 : blueprint 1 : paper 1. Works
  offline (no TLE needed). ~0.24 s a frame.
- **morph** (`studio/morph_video.py`, fourier.reveal): the same 60 Fourier circles (k = -30..30) draw a country for two
  turns of the pen (a turn = two beats), then over two more turns its coefficients slide (smoothstep) to the next
  country's, start points aligned to the previous outline; 2-4 countries from reveal's EASY list, the last morphing back
  into the first so frame n is frame 0 (exact loop). Frame 0 is one turn into the first hold: the outline drawn and named.
  Top: "the same 60 circles / draw every country", "only their sizes change". Knobs `country` (the first; the subject)
  and `palette` (reveal's). ~0.17 s a frame.
- **brick** (`studio/brick_video.py`, retro.vibes.arcade, paused page): a pixel brick breaker at 270 x 480 shown at 4x
  with scanlines, our own 5x7 font. Scripted: the ball leaves the paddle on every beat, breaks the next brick half a beat
  later, is back on the paddle on the next beat; the wall comes down row by row from the bottom (`order` sweep / zigzag /
  scatter inside a row), bricks burst into falling pixels, the screen jumps a pixel on kicks, score 100 a brick; behind
  the wall is the song's title, glimpsed through the seams; STAGE CLEAR on the last brick. 2-6 rows of 7 (one brick a
  beat, so ~3 rows on a 15 s stretch at 120 bpm). `palette` arcade 2 : neon 1 : pocket 1. ~0.02 s a frame.
## strings (physics.bounce.lab; built 2026-12-16, no nightly target until Dylan has seen the sample)
`studio/strings_video.py`, from Dylan's reference reel (a dark page, a counter doubling 2, 4 ... 8,192 at the top, a
glowing ball tearing down through a tall box of thin horizontal lines that bend into V fans, snap and hang from the
walls as curtains, the camera following it down). What is simulated: a column 720 px wide of horizontal strings 7 px
apart, each a chain of 97 point masses pinned to both walls (explicit mass-spring, tension only, damping along each
spring, 40 substeps a frame). Every point the ball touches is pushed out of it and the ball takes the reaction
(momentum exchanged), so strings slow it and their tension holds it. A string snaps where the ball is once its length
passes its break strain; the halves keep the stretch they were given (they were drawn out), fall under gravity with a
little bending stiffness and air drag, swing and hang from the walls. Untouched strings are not simulated (one row
profile, broadcast); halves that stop moving are frozen and still drawn.
- **The doubling.** The number is the ball's weight; it doubles on the song's beats, 1, 1, 2, 2, 2, 4, 4, 4, 8 ...
  beats apart (each doubling of 2+ beats on a beat divisible by its gap: half bars, bars, two bars; none in the last
  0.7 s), so the falls get longer like the reference. The column is made of **layers**, each twice as stiff and heavy
  as the one above: the sim runs in units of the current weight, each string carrying rho = 2^(layer - stage), and a
  layer the ball outweighs also breaks sooner (break strain 0.985 + 0.345 rho; the layer under the ball holds 2.5x
  its weight). So at weight 2^k the ball rests in a V fan on layer k; when it doubles that fan gives way and the ball
  tears through to the next layer. Choreography on top of the physics: the doublings' beats, each layer's thickness
  (sized so the ball falls ~60% of the time to the next doubling, at the ~1,100 px/s it tears through a weaker layer,
  measured on the sim: `FALL_V`), and a pluck on every beat (break strains dip 12% for that frame) so snaps bunch on
  the hits.
- Drawing: every string is a 1 px line splatted additively into a float buffer (samples every 0.6 px, bilinear), a
  quarter-size glow, then a soft tone map; the stack below the ball is its own row profile over a faint tint of its
  layer's colour; the ball is a crisp antialiased core, a halo and a beaded 0.3 s comet; the colour runs down the
  layers (cyan -> blue -> violet on `abyss`). The number sits in a dark disc at y 300 and pops on each doubling;
  credit at y 1470. polish look `strings`.
- Knobs: `palette` (abyss 3, ember, mint 2, ice; the subject), `ask` (deep "how deep does it go?" 2, weight "its
  weight doubles on the beat", none), `start` (where the ball comes in). The .json's `plan` holds the land frame,
  doubling frames, counts, layer sizes and the number of snaps. Captions captions/strings.txt name no knob.
- talk 23-38 s: lands at 0.47 s, 8 doublings to 256, ~1,100 snaps, ~8,000 px of fall; 450 frames in ~4 min on 2 cores.
- Measured against the reference (frame differences at 270x480, first 15 s): reference motion 8.5 / lit 13% (720p, its
  compression noise included), ours 6.4 / 15% (talk 23-38, abyss). Gaps: its curtains form thick ribbon sheets that arc away from the
  walls (ours relax to near-vertical bundles along the walls within a second); its count reaches 8,192 over 64 s
  (ours ~256 in 15 s); it reads as a camera on a long fall more often (our ball rests in a fan for part of each gap).

## bauhaus (tiny.code.loops; built 2026-12-16, no nightly target until Dylan has seen the sample)
`studio/bauhaus_video.py`, from Dylan's @okazzsp screenshots (flat Bauhaus/Swiss generative motion graphics; their
reels do 1-4K views, the grid of rotating grey cylinders with coloured ends 381K). On tiny.code.loops because the page
is "a short program and what it draws": the picture fills the frame and a translucent editor over it (y 262-~600)
holds the program, 4-5 lines, the first `from bauhaus import *`; that program is exec'd every frame, so what is shown
is what runs. It types itself in over 0.6 s; the `e` token lights on every beat; status and credit sit on a plate at
y 1420-1500. In scope: `b` (beats since the bar line before the clip, from the song's measured grid), `e` (b with each
beat eased: hold, quick move, hold, so everything moves ON the beat), `k` (kick), `PAL` and the helpers. Shapes are
cv2 polygons/circles at 1/16 px with antialiasing (crisp at 1080x1920, no new dependency); polish look `bauhaus`
(barely any glow, fine grain).
- Looks (`look` knob, the subject; cylinders 4, the rest 1): **cylinders** (the hero) a checkerboard of grey
  cylinders, each a real orthographic 3D cylinder seen from 26 degrees up: body shaded per pixel from its exact surface
  normal (in orthographic view the normal depends only on the offset across the projected axis), the end facing you a
  flat disc (the other end a different colour, so a full turn shows both); every beat a quarter turn about the
  vertical, neighbours a quarter turn apart so half show their side while the rest face you; a perfect 4-beat loop.
  Why it works: a strong 3D read from flat shading, one continuous rhythmic motion everywhere at once, a loop with no
  seam. **blocks** an isometric field of square columns rising and falling in a ripple from the middle. **dots** a
  Swiss dot grid; rings of colour and size run out from the centre a ring a beat. **pack** ~400 packed circles pop in
  (overshoot) from the middle outwards, 24 a beat, until the frame is full. **tiles** Bauhaus tiles (quarter circle,
  half, diamond, ring, triangle, two halves) each turning a quarter on the beat in a diagonal wave, clipped to the
  tile. **routes** thick round-capped lines walking a dotted 9x16 grid, a cell a beat. **symbols** outline o, square,
  x, +, diamond in neon on black, changing in a wave from the middle.
- `palette`: bauhaus (cream paper), swiss, okazz (white), neon (black). cylinders and symbols are always on black
  (near-black colours are dropped there). Captions captions/bauhaus.txt (the page's footer and tags).
- tests/test_bauhaus.py: the programs are short and are the code run; every look draws; cylinders repeat exactly
  every 4 beats and move between beats, not on them; frames are deterministic.

## duel (earth.data.live; built 2026-12-16, target paused until Dylan has seen the sample)
`studio/duel_video.py` (+ `studio/usmap.py`), from Dylan's @deardataa reference ("Does your state have more X or Y?").
- **duel mode**: the question with both names as wordmark badges in brand colours (`assets/logos/<key>.png` is used
  instead when it exists), two chips with a running tally of states won, a tug-of-war bar ("18 of 51"), a US map
  (Albers equal-area, Alaska at 0.35 scale and Hawaii as insets; DC a dot) whose states pop in on the beats in the
  colour of the side with more, a ticker under the map with that state's two real counts, and on the last downbeat
  that leaves ~3 s: "Walgreens wins 26–25", the loser's chip and states greyed, the winner's states pulsing, both
  national totals under the bar. States with neither (Dollar General/Tree in AK, HI) stay grey.
- **most mode**: "Which state has the most national parks?": a one-colour ramp (says "total"), states fill in rising
  order (zero drops out to the page), a top-5 list builds 5th to 1st, the 1st on the reveal downbeat; ties share a row.
- Data: `studio/data/duel/<id>.json` (`kind`, `question`, `sides` with map colour and badge, `counts` for all 51,
  `source`, `source_short` shown under the map, `dates`, `checked`). Shipped by hand 2026-12-16: `pharmacy` (CVS vs
  Walgreens, store locators via github.com/stiles/locations, CVS Feb 2024 / Walgreens Nov 2024, 25–26), `dollar`
  (Dollar General vs Dollar Tree, Sep / Jun 2024, 36–13), `national_parks` (NPS, checked park by park). The stiles
  Starbucks and McDonald's scrapes were left out (Starbucks had 0 in Maine and New Hampshire, McDonald's 0 in AK/HI:
  incomplete). `scripts/fetch_duel_data.py` (workflow `duel-data`, on push of the script, monthly, or by hand)
  writes coffee, warehouse, pizza, burgers, burgers2, home, groceries, big_box from All The Places
  (CC0) and lighthouses_ski (OSM, ODbL) and quakes_tornadoes (USGS, NOAA SPC); a matchup under its sanity floor is
  not written (nor one outside its floor..ceiling: the first run's Costco 1,882 and Sam's 1,127 counted gas
  stations and pharmacies; stores are now filtered and de-duplicated). First run 2026-12-17 (ATP run 2026-12-05):
  pizza (Domino's 37 – Pizza Hut 12), burgers2 (Burger King 34 – Wendy's 15), big_box (Walmart 42 – Target 9),
  quakes_tornadoes (USGS M2.5+ 2016-2025 vs NOAA SPC tornadoes); the second run, filtered, added warehouse (Costco 654,
  Sam's Club 589); Trader Joe's (663) stayed out over its ceiling; Overpass (lighthouses/ski areas) timed out both runs; Dunkin' and Lowe's spiders had no output that run,
  McDonald's came back empty (coffee, home, burgers wait for a run that has them).
- Knobs: `pair` (the data file), `palette` (paper 2, night), `order` (shuffle, sweep west to east, suspense: widest
  margins first, the close ones one a beat at the end). ~21 s at most; exits 3 under 12 s. polish look `duel`
  (flat). Captions captions/duel.txt; keywords `duel`. tests/test_duel.py.

## race2 (algorithm.races; built 2026-12-16, target paused until Dylan has seen the samples)
`studio/race2_video.py` (topics in `studio/mathviz/pi.py`, `studio/mathviz/primes.py`), the math kit's look and
3-2-1-GO like sorts/paths, a separate style so the live `race` style's topic odds and learned knobs are untouched.
- **pi**: four lanes, the same number of steps each (a polygon doubling / a series term / 20 darts): Archimedes'
  hexagon doubled with s' = sqrt(2 - sqrt(4 - s^2)) (no pi used) gets 3.14159 at 8 doublings (1,536 sides); the
  Nilakantha series for good at term 46; Leibniz and the darts never in the clip (Leibniz needs ~200,000 terms). Each
  lane: a picture (the polygon in its circle; distance to pi on a log scale; the darts in the quarter circle), the
  estimate with the digits that agree with pi lit. The tick rate puts Nilakantha's finish on a bar line (beat 16 of
  24, 28 of 44); then the results card.
- **primes**: 2..400 as a 40 x 10 grid per lane, one operation a tick: trial division by every divisor (14,447 ops),
  up to the square root (1,561), the sieve of Eratosthenes (910: crossed-out cells sink, primes light). The root's
  finish lands on the bar line; "every divisor" is still around 110.
- Knobs: `topic` (pi, primes), `beats` (24, 44), the kit's look knobs, pi's `lanes` (shuffled, fixed).
  Captions captions/race2.txt (true of both); keywords race2-pi, race2-primes. tests/test_race2.py checks the numbers.

## hose (rubberhose.radio; built 2026-12-16, target paused until Dylan has seen the sample)
`studio/hose_video.py`: a rubber-hose cartoon of our own, so the page has something that is not a cut of
public-domain cartoons. Drawn every frame with OpenCV anti-aliased polygons (no new dependency) on a grey canvas, then
printed: tint (sepia, mono, twostrip), grain at quarter size, flicker, gate weave, scratches and dust, vignette.
- The cast (ours; checked against the obvious: no round black ears, no Mickey-style face mask, no studio's
  character): **drum** (a bass drum with a face on its skin, noodle legs, sticks in white gloves coming down on every
  kick and snare, alternating, impact lines), **horn** (a round black fellow, white round face, derby hat tipping,
  bow tie, trumpet tilting up on the beat, cheeks puffing with the vocal and kick, notes floating out every two
  beats), the **sun** and two **trees** with faces bobbing and swaying (the "everything dances" trope). Pie-cut eyes,
  four-finger gloves with three stitches, big shoes with a shine, hose limbs (one Bezier, no joints).
- Motion: one bounce function on the song's measured beats (down and squashed on the beat, stretched at the top),
  limbs alternate beat by beat, blinks on bar ends, marquee bulbs chase on eighths. The marquee (y 255-480) carries
  the song title in Anton and "CLOSE QUARTERS PICTURES"; the small credit at y 1452.
- Opening iris half open on frame 0 (fully open by 0.4 s); the iris closes on a THE END card 2.3 s before the end
  and holds; the last 9 frames fade into frame 0.
- Knobs: `tint`, `stage` (hills with the sun, theatre with curtains), `lead` (who is drawn in front). Up to 18 s;
  exits 3 under 10 s. ~0.05 s a frame. Captions captions/hose.txt; keywords `hose`. tests/test_hose.py.

## spot (zoom.into.art; built 2026-12-16, target paused until Dylan has seen the sample)
`studio/spot_video.py`: spot the difference, so the viewer looks into the painting instead of being shown it. A wide
CC0 work from the art library (w >= 1.2 h; never one the page has shown, as zoom/artplay) hangs twice between y 372
and 1420 in a gilt or plain frame. The lower copy gets `count` (3 or 5) changes, each in a busy spot (Laplacian
energy), at least 2.2 patch widths apart, each a different kind where it can be: a detail mirrored, a detail painted
out (cv2.inpaint over its edges), a patch copied from beside it, or (last resort, the easy one) recoloured; every
change must move its patch by >= 13/255 on average or another is tried; patches are feathered so no seams show.
- While you look: "3 differences" and a timer bar running out (seconds left), a loupe (2.2x) wandering the lower copy
  to a new spot each beat (never parked on a change), a small push on the kicks. Then the circles draw on, one a beat,
  numbered, on both copies; the last lands on the last bar line that leaves ~3 s; the header becomes the work's title
  (Fraunces) and "artist, date · museum".
- `CQ_ART_NOPULL=1` reads only what is in studio/art/cache (a cloud session cannot pull the whole library).
  Captions captions/spot.txt; keywords `spot`. tests/test_spot.py.

## years (vintage.media.archive; built 2026-12-16, target paused: the page itself is paused)
`studio/years_video.py`: the answer to the 2026-11-27 originality notice. Not an old print reposted but a sequence of
ours cut from many: the footage library's theme `silent` (films published 1905-1930), one film per year, in year
order, a cut every 2 beats (4 when the beat is under 0.42 s); with more cuts than years each year holds longer. Each
film's liveliest clip (index `motion`), never one the page has shown (CQ_USED; the json's `segments`).
- Frame: a projector gate (`gate` strip: black stock with sprocket holes; card: a cream museum mat), the picture
  4:3 at 920 x 690 (y 612), cropped to fill. Over it a year counter (Anton, y 330-556) whose changed digits roll up
  on each cut, clipped to its band; a header "FILM, ONE YEAR A CUT · 1905–1929"; under it a museum label with the
  film's title (Fraunces; a trailing year stripped) and "Internet Archive / Library of Congress · public domain
  (year)": all from footage/index.json. Credit at y 1500.
- Grade in code: grey, an S curve, `tint` (sepia, silver, cyan like tinted stock), flicker, grain, dust, scratches,
  vignette, gate weave with a jolt on the kick, a 3-frame splice flash on each cut. Loops into frame 0.
- `CQ_FOOTAGE_NOPULL=1` reads only studio/footage/cache. Captions captions/years.txt; keywords `years`.
  tests/test_years.py.

## listen (retro.vibes.arcade; live 2026-12-16, 1 a night, experiment; Dylan: "That one's great!")

"talk by close quarters on every retro device": the song cut on bars, every two bars (one for slow songs) a new device
in its own PS2-era 3D set, and the audio of that stretch **really processed** to sound like that device. Review and
the PS2 checklist every frame is held to: [[reviews/2026-12-16-retro-listen]] (old GTA / Tony Hawk / Bully, not flat
low-poly: Dylan rejected that look twice).

- Files: `studio/listen_video.py` (plan on bars, audio, HUD and words, encode), `studio/listen/render.py` (Blender,
  streaming one PNG a frame, deleted as read), `studio/listen/rooms.py` (the sets), `studio/listen/ps2kit.py` (meshes
  with chamfers, baked vertex light, fog node group, additive star coronas, blob shadows), `studio/listen/textures.py`
  (muddy photo-like procedural textures; `python studio/listen/textures.py /tmp/tex.png` draws them all),
  `studio/listen/fx.py` (the devices' sound), `studio/ps2look.py` (bloom, 35% trails, warm San Andreas haze, ordered
  dither, smooth upscale: reusable by nyc.daily.aesthetic).
- Sets: `vinyl` (bedroom at night: turntable with dust cover, tonearm, amp with VU needles, speakers pumping, shelves of
  single records and tapes, rain on the window, cat, steaming mug, string lights), `boombox` (brownstone stoop in orange
  smog: cones with grille bars, EQ display, tuning dial, traffic, manhole steam, pigeons), `walkman` (night bus:
  moquette seats, straps swinging, city sliding past, tape case with J-card), `car` (tape deck in the dash at night,
  wipers, rain, street lights rushing, gear stick, vents, door speakers), `jukebox` (diner: bubble tubes cycling,
  records turning, neon, stools, booths, fan), `handheld` (bedroom floor: the console's screen redrawn every frame as a
  4-green EQ, CRT, cartridges, comics, cube).
- Sound (`fx.DEVICES`): filters (drawn in the HUD as the device's frequency response with the live spectrum) plus
  character: drive, wow/flutter, crackle and pops, hiss, bit/sample-rate crush, mono, a room, AM fading, a Discman skip,
  and an intro sound (needle drop, play click, radio tuning). Levels are matched in K-weighted loudness (LUFS-style,
  `fx.loud`) so the cut is the change, not volume; 30 ms crossfades. 2026-12-16, Dylan on the sample: "very close but
  the EQing needs to be stronger": vinyl 40 Hz-10 kHz, loud crackle, slow wow; car +10 dB under 120 Hz, cut above
  6 kHz, rain and road audible; jukebox mono 150 Hz-6 kHz, mid bump, short room; Walkman 120 Hz-9 kHz, audible wow and
  flutter, hiss; boombox mono 200 Hz-5 kHz, pushed mids, hard clipping, slapback; handheld 400 Hz-4 kHz, 4-bit/8 kHz,
  buzz. He also asked for smaller text: the title block is ~60% of its first size, the device line ~65%.
  Also defined, no set yet: radio, discman, tv, phone, gramophone, now (the master untouched).
- Render: Cycles, one sample a pixel, near-zero box filter, emission-only materials (texture x baked vertex light,
  fogged by camera distance): ~0.3 s a frame at 432x768 on 2 cores, a 24 s video in ~2.5 min here. Needs bpy
  (studio.yml installs it when nightly.yaml has `style: lowpoly` or `style: listen`).
- Knobs: `mode` (tour / decades: oldest device to newest), `first` (the cover's device; SUBJECT for freshness),
  `bars` (2 / 1 a device), `count` (4 / 5 / 6 devices), `light` (night / golden: warm ambient and a low sun / snow:
  cool ambient, pale fog outdoors, flakes falling where each set says, no rain), `grade` (sa: San Andreas warm haze /
  vc: Vice City magenta night / cold: blue), `title` (every: "ON EVERY RETRO DEVICE" / year: "BUT IT'S 1987" (a year
  drawn per video) / speakers: "THROUGH EVERY SPEAKER YOU GREW UP WITH"), `hud` (eq / none), plus `credit`. Exits 3
  when fewer than four devices fit the window (join 26).
- Variation (Dylan, 2026-12-16: "let's make sure we vary them too"): each device also draws its place per video
  (`PLACES` in listen_video.py, written to the video's .json as `places`): vinyl bedroom or **record store** (bins,
  sleeves up the wall, RECORDS neon, strip lights), boombox stoop or **basketball court** (chain-link fence, hoop, the
  boombox on a bench), Walkman night bus or **park bench** (lamps, trees, bushes, pigeons), car rain or **sunset**
  (dry, a low sun in orange haze). Not built yet (asked for): jukebox in a bowling alley, handheld in a car's back
  seat. Camera: one of three orbits per device, drawn per section. Song windows vary across the album as nightly does.
- Sheets: `CQ_WINDOW=23,49 python studio/listen_video.py studio/songs/talk 5 /tmp/sheet.png --frames 40,160,290`
  (`--full` also saves each frame); `CQ_KNOBS='{"first":"boombox","mode":"decades"}'`.
- Tests: tests/test_listen.py (devices' spectra, sections on downbeats, decades order, frame size and safe area,
  captions clean, one real frame of every set when bpy is present).

## cs (algorithm.races, live 2026-12-17)

`studio/cs_video.py` + `studio/csviz/` (core.py: cairo vectors at 1080x1920, Inter + Latin Modern from `fonts/` through Pillow masks, bloom, drifting dot grid, eased motion, kick pulses). 32 beats, question on frame 0, every number computed. Topics: `memory` (if L1 took 1 s: the hierarchy as low-poly slabs, a request falling through, latencies x2e9), `bigo` (curves rescaling, then six lanes racing one log clock at 1 us/op: n^2 11.6 days, 2^n 10^301,016 years), `bsearch` (binary search zooming into a million vs a linear scan). ~50 s a video on 2 cores. Next topics: CPU scheduling, paging, deadlock, cache lines, pipelines, hash tables.
## familiar (retro.vibes.arcade, live 2026-12-17)

`studio/familiar_video.py` (Blender via the listen kit, `studio/listen/rooms.py` `Rooftop`): one held, slowly drifting PS2 shot of someone sitting on a rooftop ledge, back to us, over a generic skyline at dusk or night; plain song; one small nostalgia line mid-frame ("this feels familiar..."). Knobs: set, light, line. Dylan (2026-12-17): good enough to post, keep improving: more places (mall atrium, cul-de-sac at dusk, boardwalk, empty arcade, CRT bedroom), better backgrounds and characters, more animation.


## arcade3d / nycroute (studio/animkit_video.py)
Short 3D game-style scenes from open-source templates (MIT, artemnovitckii/claude-animation-skills) vendored in `studio/animkit/`: HyperFrames drives three.js + GSAP in the runner's Chrome (`bash studio/animkit/setup.sh`). `arcade3d` (retro.vibes.arcade) = `ps2` (a grandma getaway chase) or `sims` (a kitchen fire); `nycroute` (nyc.daily.aesthetic) = `map-route`. Words, places and hooks come from `studio/animkit/specs.py` and go through knobs (`skill`, `title`, `joke`, `prompt`, `message`, `wallpaper`, `area`, `place`, `hook`), so the learner sorts them. Rules: our own titles (never the real game's), the life-sim crystal hidden (`gem: false`). Samples: `anim_try.yml` on the `anim-try` branch → branch `anim-try-out`.


## feel (sonic.dancer, 2026-12-18)
`studio/feel_video.py`. After @thebasstheory.co "WHICH BEAT DO YOU FEEL?": corner-bracket card, header (SONIC DANCER, RHYTHM / nnn), two-line question, two neon stick dancers in panels A (cyan) and B (pink), tick rows with a playhead, "A / B · WATCH BOTH." then "OR BOTH? LISTEN AGAIN.", outro = song credit. The numbers are true: A on every beat and B on every other beat of the song's tempo; under 115 BPM, A every 8th note and B every beat. Dancers are angle poses through forward kinematics, snapping to each new pose on the hit. Knobs: ask, moves (shuffle, pump, twostep, rock), accent (neon, acid, sunset). 1080 x 1920, cairo via studio/csviz/core.py, ~16 s.

## bassspot (sonic.dancer, 2026-12-18)
`studio/bassspot_video.py` (not `spot`, which is zoom.into.art's spot-the-difference). After @thebasstheory.co "WHERE'S THE BEST SPOT FOR BASS?": two speakers and a DJ box over a floor heat map, two chibi dancers walk from a cold spot (A / WEAKER BASS) to the hottest (B / FOUND IT.), ten-step meter. The map is the song's own bass note (strongest 30-160 Hz peak of the stretch) from two speakers with one bounce off each wall (2D image sources); the label gives note and Hz. The sound follows the lead dancer: the master split at 150 Hz, the low part turned down by up to 14 dB where the field is weak, so the bass audibly arrives at B. Knobs: room (club, basement, hall), ask.


## the duo (studio/duo.py, 2026-12-18)
Two drawn characters after the EDUCATION cover art: red shirt + floppy Santa hat, blue shirt + pointed elf hat (light-blue band, white pompom), both open over a white shirt. Dylan: use them in most content across the accounts, each in that format's own style. Characters, not the band: no photo faces, no likeness, so they may appear on niche pages. `duo.hat(c, x, y, r, tilt, 'santa'|'elf', line=..)` for any cairo style; palette RED/BLUE/FUR. Live in: feel (accent `duo`), bassspot (chibis), the sims kit (trip, moment, nostalgia kid: spec/knob `duo`, makeSim `hat`), lowpoly (what.if.town: hero and buddy).

Since 2026-12-19 a knob `duo` in each of these (`K.pick('duo', duo.PICK, rng, weights=duo.ODDS)`: santa 2, elf 2, none 1, so on four videos in five; the value says who leads; its own dice, so a style's other knobs come out as before; recorded, so the learner compares):
- **physics** (circle, rings): the ball is his colour and wears his hat (drawn crisp over the bloom, the hat leans against the motion); two balls are one each; past 16 balls the hats come off; a grown ball keeps a small hat on top. Not the ring escape (9 px ball: knob dropped).
- **stopit**: the two as box people (`duo.box_person`) at the road's edge a dozen metres past the thing, on the side it does not fly to; they hop when it is hit.
- **strings**: the ball as his ball and hat, over the glow. **tubes**: the marble in his colour and white with a 3D hat that rides on top and does not roll (spec `duo`).
- **race** paths: one of them runs the maze (the cell being looked at), the other waits at the exit. sorts, and **race2** pi and primes: the podium, one beside `1st`, the other beside `2nd` (`kit.duo_pick`, `kit.duo_place`).
- **cs** bsearch: one is the probe that drops on the middle, the other walks the one-by-one bar. memory and bigo have no pair to be: not asked there.
- **notes pages** (notes, notes_her, notes_him, notes_date, notes_college; `duo`: sticker 4 in 5 | none): one small sticker of the two (`duo.sticker`), a little turned, under the thought (gradient card) or at the block's lower right corner; left off (and the knob dropped) when the text fills the band, and on the poster setting. To switch it off on a page: `retire: {duo: [sticker]}`.

Helpers for styles that do not draw with cairo: `duo.hat_cv / ball_cv / head_cv(img, x, y, r, ..)` on an RGB array (uint8 or float, antialiased, cached), `duo.head` (cairo), `duo.avatar(kind, size)` and `duo.sticker(size)` (PIL RGBA), `duo.box_person(kind)` (boxes), `duo.kinds(pick, n)`.
Looked at and left alone: marble (8,192 one-cell marbles), smoke (already has its Santa; seasonal), fluid (off), the breakdown's line-art people (rooms2d/stage2d: band pages, the band's own stage), illusion's point-light walker and psy's portal walker (the dots are the illusion), cursor/lofi/lyric (band cut-outs, band pages only).


## tubes (physics.bounce.lab, 2026-12-19)
`studio/tubes_video.py` + `studio/animkit/skills/marble/tubes.html`. After @marblemusic4d's First Note Challenge. A red-and-white marble bounces down and back and forth through dark metal tubes; each hit lights a tube (rainbow, neon or warm) on a melody note of the song, read from the vocal stem (else the lead stem) with pyin, octave slips folded; a beat fills rests over 1.5 beats. Sound: the song alone (no piano, Dylan). Frame one: 'This marble plays “<song>”'; a note counter; the credit. Knobs: palette, turns (zigzag | wander). 12-18 s, trial lane.
