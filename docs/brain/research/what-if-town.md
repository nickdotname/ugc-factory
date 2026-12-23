# what.if.town: review, research, plan (2026-12-01)

Back to [[styles]]. Dylan: "The what if town videos need a ton more improving. Deeply review and research."
Account: [[accounts]] `@what.if.town` (campaign `lowpoly_stories`, style `lowpoly`). Built from this note:
`studio/town_video.py` + `studio/lowpoly/town.py` (the old `studio/lowpoly_video.py` stays as the fallback).

## 1. What we posted (blunt)

Four of the latest renders, pulled from the `render-lowpoly_stories-*` releases, a frame a second (the frames were
looked at in the session's /tmp/review/town/posted/v1..v4; not kept in the repo):

| video | story | length | verdict |
|---|---|---|---|
| 11-30 `c971b35f` (Epilogue: Dismissal) | car: "your car got faster the louder the song" | 17.6 s | 5 s of a grey car on a street, then **12 s of one static high shot** of the town with "ALL THE WAY UP" and a few grey cubes. The car never gets faster. No payoff. |
| 11-30 `fb411494` (Prologue: Before) | thermostat: "it snowed every time someone touched it" | 6.5 s | A box person in a kitchen, a close-up, then a night town. **It never snows.** Cut at 6.5 s. |
| 11-29 `2de8c06c` (Subway Maintenance) | ex: "your ex appeared every time you said their name" | 12 s | The closest to working: a walk, a face, a crowd, green copies filling a street. Copies are tiny; the box people read as placeholders. |
| 12-01 `094d7e06` (Fixation, queued) | snooze: "every snooze aged you one year" | 6.0 s | Premise, then four seconds of the same box face saying SNOOZE. **The payoff ("grandpa") is never reached**: the clip ends first. |

Against the questions a scrolling viewer answers in a second:

- **Premise in frame 0?** Half. The whole question is at the top (Montserrat 60, y ~290, inside the safe area), but the
  picture under it says nothing (a grey car, a box person in a grey room).
- **Does anything happen?** Rarely. Shots are generic stock kinds (walk, face, town, room) with an optional effect;
  nothing in the picture *is* the premise. "blast" is a handful of grey cubes; "many" is copies too small to see.
- **Payoff?** None in 3 of 4. Two were cut at 6-6.5 s by nightly's `short` cut (the 6-9 s loop is the default for
  every picture style, CUT_PRIOR 3:2:1), so a 4-5 shot story could never finish.
- **Readable at phone size?** No. The kit buildings and cars render **flat grey**: Workbench in MATERIAL mode shows a
  material's viewport colour, and the glTF kits keep their colour in a texture, so every Kenney model was grey. The
  people are our own boxes (the CC0 blocky characters the repo already downloads were never used). Faces fill the frame
  for seconds; the town shots are high, static and grey-on-grey.
- **Text?** Legible (white with a heavy black stroke, 118 px chunks at y ~1110, credit at y ~1476): inside 250-1500.
- **On the beat?** The words are; the picture is not (a 3.5 % zoom punch on kicks is the only motion on most beats).
- **True?** No: "it snowed" (no snow), "got faster" (no speed), "the city is full" (a few copies). The post captions
  were the bank's "what if" / "it starts small", not the story.
- **Numbers:** none to learn from. `cqdash/data.json` (2026-12-01): 6 followers, 11 media, no per-post metrics
  (`m: {}`: the account has no insights yet).

## 2. Research (what works in this niche)

Text sources (TikTok/YouTube pages themselves cannot be read from here).

**Format and beats**
- What-if format guide ([kineclip](https://kineclip.com/blog/what-if-video-format-guide-2026/)): state the
  hypothetical in one clean sentence in 0-3 s (no "have you ever wondered"); then 2-3 consequences ordered "from
  plausible and immediate to distant and dramatic", each following from the last; the classic failure is "three
  facts of equal weight instead of rising stakes"; the closing line "resolves the tension, flips the premise, or
  connects it back to something true". Vague premises ("what if everything changed?") fail.
- Loops and length ([virvid](https://virvid.ai/blog/looping-structure-shorts-retention-2026)): 20-25 s and under is
  the highest-completion range; keep motion through the last frame (a freeze says "over"); match the last frame to the
  first where possible; the CTA goes in the caption, never on screen.
- Jake Fellman (3D animated mini-stories, 9 M subscribers in a year; [YouTube blog](https://blog.youtube/creator-and-artist-stories/11-tips-from-youtubes-fastest-growing-creator)):
  mini-stories with odd plots, often under 20 s, that "end before viewers see the ending coming"; "short-form is 99 %
  content": title/tags/posting time play a minor role; repeat a format, new format every 6-8 months.
- Land of Boggs ([Tubefilter](https://www.tubefilter.com/2022/05/11/creators-on-the-rise-the-land-of-boggs/amp/)):
  characters designed as simple shapes "quick to storyboard and animate"; the test is "what's the funniest version
  of something?"
- Kurzgesagt ([process page](https://kurzgesagt.org/youtube/)): the narration's timing drives the animation; a visual
  metaphor is sketched for every line; music and sound effects are made per video; recurring characters carry the
  emotional connection. Style: rounded shapes and bright, saturated colour ([U-M Arts](https://artsatmichigan.umich.edu/ink/2019/09/27/simple-bright-beautiful-the-work-of-kurzgesagt)).

**Art direction**
- Miniature/diorama look ([Wikipedia: miniature faking](https://en.wikipedia.org/wiki/Diorama_effect)): a high
  camera looking down, shallow depth of field ("blurring increases with distance from the plane of focus"), more
  contrast and more saturation ("brighter colours of a painted miniature"), and, in video, motion a little faster
  than life.
- Blender Studio's *Wing It!* ([shading and rendering](https://studio.blender.org/blog/shading-and-rendering-of-wing-it)):
  outlines "did most of the work in clarity and 2D appeal" (more than planned); flat base colours; shadows kept only
  for simple, important shapes; what the viewport shows is the render.
- Townscaper ([Game Developer](https://www.gamedeveloper.com/game-platforms/how-townscaper-works-a-story-four-games-in-the-making)):
  crisp outlines at any distance, a style that stays readable zoomed out, small ambient life (birds) that reacts to
  the town; the interesting part is the *transition* (what happens when something changes).
- Kenney's own preview renders of the kits we use (studio/lowpoly/cache/*/Preview.png): soft key light, AO, bright
  palette, blocky characters with faces. That is the look the kit was designed for.

**What it means for us** (craft list the build follows)
1. Frame 0: the question in words *and* the thing it is about, in the middle of the frame.
2. One rule, visibly applied a step at a time, every step bigger than the last; a counter/label per step that says
   exactly what the picture shows (the count on screen is the count in the label).
3. Each step lands on a beat with weight: overshoot, squash, a landing, a shake; the camera cuts on that beat.
4. Payoff: the extreme state, seen whole (pull back), plus one line that lands it; motion continues to the last frame.
5. 10-20 s, never the 6-9 s loop (a story cannot finish in it).
6. Diorama look: town on a slab, high three-quarter camera, depth of field, outlines, saturated pastel roofs, sky.
7. The caption opens with the premise (search, share preview, and true to the video).

Recurring formats that suit the town (all built as rules, see below): "day 1 vs day N" counters (snow week 1-4,
nights 1-7), "what happens if X for a minute" (cars rain 0:10-1:00), scale escalation (grow x2 per lie), "how a town
reacts" (people stop, stare, run; swim; cheer).

## 3. Plan (ranked: gain / cost)

| # | item | gain | cost | status |
|---|---|---|---|---|
| 1 | Stories as **rules** that change the town a step at a time (grow, clone, float, flood, snow, rain, stack, vanish), 24 stories, labels true to the picture | the premise is the picture; real escalation and payoff | new renderer (studio/lowpoly/town.py), new bank | **built** |
| 2 | Never cut a story to the 6-9 s loop: `lowpoly` gets only `tight` (10-20 s); the renderer caps at 18 s | the payoff is always reached | one line in nightly.py | **built** |
| 3 | Kenney kits shown in colour (Workbench TEXTURE mode), the kit's blocky characters instead of our boxes, recoloured roofs (5 roof colours) | readable, attractive, varied | small | **built** |
| 4 | Diorama art direction: slab with earth sides, ring of trees, sky gradient per `light` knob, outlines, cavity AO, depth of field, contact shadows, polish bloom/grain | cohesive look | small; Workbench shadows were dropped (2 s/frame) for contact discs | **built** |
| 5 | Camera language: hook push-in on the square; a cut on every step beat (low worm's-eye, street, three-quarter, top-down); payoff pull-back; dolly follows the size smoothly; occlusion check (ray casts) so no shot opens on a wall; passers-by near the lens hidden | purposeful moves, nothing blocks the subject | moderate | **built** |
| 6 | Weight: out-back easing on growth, staggered pop-ins with overshoot, falling objects with gravity + bounce + camera shake, squash on stacking, walk/run/cheer/shock/swim poses | things feel physical | moderate | **built** |
| 7 | Caption = premise (`plan.caption` -> src/cli.py TEXT_CARD_STYLES) and a bank without generic "what if" lines | true captions, searchable | tiny | **built** |
| 8 | Voice: premise read over the hook, payoff line read at the payoff (Kokoro, song ducked) | voice A/B kept | reuse voice.py | **built** (untested locally: no Kokoro here) |
| 9 | Sound design: a whoosh on each cut, a thud on landings, a pop on labels, mixed under the song | stronger beats | needs CC0 SFX + mix code | backlog |
| 10 | More rules (melt, spin, swap sizes, traffic jam, day/night speed-up) and a seasonal skin (autumn trees, snow roofs) | variety | ~40 lines each | backlog |
| 11 | EEVEE with real soft shadows and bloom | nicer light | 5-20 s/frame on CPU: too slow on runners | rejected |
| 12 | Remotion + @remotion/three | React tooling, springs | new node+Chrome install (~375 MB, disk-tight here), three.js on SwiftShader is slower than Workbench, our assets/animation already work in bpy | rejected for this page |

Why Blender and not Remotion: bpy is already installed on lowpoly nights in studio.yml, the CC0 kits are glTF that
Blender imports in 0.1 s, and Workbench renders a 720x1280 frame with outlines, cavity and depth of field in
~0.5-0.8 s on two cores. Remotion would add Node + Chrome to the job and run three.js on a software GPU for the same
picture. Remotion stays the tool for typography-led formats ([[remotion]]).

## 4. Built, measured, still weak

- Samples (session only, /tmp/review/town/): `town_new_1.mp4` ("lie": grow person, golden, Talk 23-38 s) and
  `town_new_2.mp4` ("carsrain": rain car, day, Notta Problem 40-54 s), both voice off (no Kokoro in the cloud session).
- Render time on this 2-core box: 6 min 25 s for 15 s (450 frames) and 7 min 30 s for 14 s with 60 falling cars,
  about 0.8-1.0 s a frame (Blender ~0.6 s, the rest compositing and x264, pipelined). A 4-core GitHub runner should be
  about 3-4 min a video; two a night.
- Still weak: the hook's first 2 s show the square before anything happens (the rule starts at the first step); no
  sound design (whooshes, thuds); the people are small in the wide shots; Workbench has no cast shadows (contact discs
  only); flood/snow surfaces are flat colour; studio.yml installs bpy 4.x and this was built and tested on bpy 5.3
  (the APIs used exist in 4.2+, and any failure falls back to the classic renderer, but watch the first night's log
  for `town renderer unavailable`); the narration path is untested here (Kokoro runs only in Actions).

## 5. Second pass (2026-12-02): review of the rebuild, more research, fixes

Dylan, on the rebuild: still needs to be "improved and more high quality like similar accounts. Deeply review and
research to improve."

**Frame-by-frame review of the two rebuild samples** (`town_new_1` "lie", golden; `town_new_2` "carsrain", day; 2 fps
sheets):
- **Hook:** 2.5-3 s of the empty square before the first step (the rule waited for HOOK_MIN 2 s or the spoken premise),
  and in "lie" the bottom half of the opening is a dark office roof in front of a tiny hero. Nothing moved in the
  first second but a slow push.
- **Readability:** in the town shots people are a few pixels; the high three-quarter and top shots are most of the
  video. The best moments were the low shots of the falling cars and the giant's body: close and from the ground.
- **Colour:** the commercial kit is grey with near-black roofs; around the square it is most of the picture.
- **Light:** no cast shadows (contact discs only), so the town reads flat; flood water was one flat blue.
- **Sound:** the song only; the labels and landings were silent.
- **Camera:** a cut on every step, but each shot was a slow orbit: no energy on the beat itself.

**More research** (text sources; the platforms' own pages cannot be read from here):
- Hooks ([OpusClip, 13.5 M clips](https://www.opus.pro/blog/video-editing-tips)): win the first 3 s; lead with the most
  interesting moment, "not a logo or a slow build"; shock/surprise openers were the most common hook in high
  performers; the first line of audio should confirm the opening frame within 1 s; "even a subtle reframe or zoom
  resets attention"; vary shot length; end a beat early.
- Kotte Animation, Blender what-if parodies ([80.lv](https://80.lv/articles/we-spoke-to-kotte-animation-about-blender-art-style-creating-the-squid-game-parody-video/)):
  nearly every video is synced to the music's tempo, which drives the camera transitions and key poses; scenes in
  3-10 s segments with the camera moving freely to show the characters; a simple "what if" premise pushed to absurd
  extremes; full commitment to exaggerated movement.
- Jake Fellman ([Tubefilter](https://www.tubefilter.com/2021/07/21/creators-on-the-rise-jake-fellman/)): series-based
  animation reusing the same models and rigs; his breakout short was 24 s; environment dressing (trees, grass,
  clouds, rock backdrops) around keyframed characters; renders overnight.
- Workbench shadows ([Blender developer docs](https://developer.blender.org/docs/features/workbench/shadow/)): stencil
  shadow volumes, cost driven by the casters' geometry (non-manifold meshes extrude every face), not by resolution.
  Measured here: 1.0 s a frame without, 2.6-2.9 s with, at 720x1280 and at 540x960 alike; per-object
  `visible_shadow` does not change it. So: our own projected shadows (below).

**Built** (in order of viewer impact):
1. Hook: the first step lands on the first beat after 0.33 s, inside an opening shot that swings in and settles over
   the first second down a clear diagonal, close on the subject; rain drops are already falling at frame 0. The
   premise narration (voice on) now plays over the first steps instead of holding them back.
2. Sound design (`studio/lowpoly/sfx.py`): synthesised whoosh (peaks on each cut), pop (labels, pop-ins, vanishings),
   thud (landings, thinned and quieter when dense), splash/stretch/poof/lift (the rule's step), boom (payoff); song
   ducked 5 dB around them, soft limit. Seeded, so a re-render sounds the same.
3. Readable characters: people at toy scale (~2.2 m, +25 %), a `close` shot near the ground and a `face` reaction
   shot from in front of the hero (whose heading now points at the action); walkers or cars between lens and subject
   hidden (line-of-sight test, not just distance).
4. Light: projected sun shadows per light (day high from the left, golden lower from the right, dusk low), ~0.1 s a
   frame; pastel commercial walls; faceted water (moving waves) and snow (drifts) with their own shadow colour.
5. Camera energy: whip pan (6 frames, blurred) into every cut, a 14 % punch-in on every step and the payoff.
6. Stories: "likes" and "followers" cut (too close to asking for them), 12 new (34 in all): small world, drive safe,
   roommates, five more minutes, sneeze, quick shower, "it's cold", "i'm bored", packages, "it'll fit", "i'll go
   tomorrow", planted.
7. Speed: models preloaded into an empty scene, bpy.ops avoided for boxes and clouds, children lists cached (imports and
   bpy.ops slow down with every object already in the scene). On the runner (town-check, bpy 4.5.17, Python 3.11): a
   7-frame contact sheet in 17-26 s including Blender's setup and the ground bake; a 12 s video in 320 s (~0.9 s a
   frame), so an 18 s story is ~8 min, two a night ~16 min.
8. Camera spring arm (`Walls` in town.py): every building's box; a camera whose line to the subject crosses one, or
   that stands in one, is pulled in along the line to just in front of it (in at once, out gently). The first full
   render of this pass opened on 11 frames of a wall and had a second of a mint office wall mid-shot: the ray-cast check
   only looks at a shot's start and middle, and orbits and whips moved the camera into buildings in between.

**Samples** (session only, /tmp/review/town3/): `town3_1.mp4` "quick shower" (flood, day, Notta Problem 40-54 s),
`town3_2.mp4` "drive safe" (rain cars, golden, Talk 23-38 s), `town3_3.mp4` "five more minutes" (clone, dusk,
Fixation 30-45 s), each looked at a frame a second and the first 24 frames one by one. Iterations they forced: the
spring arm (walls), the reaction shot pulled back to 7.6 m and dropped from clone stories (copies crowd the lens),
the hero counted as one of the "N of you", and the effects raised from inaudible (+0-1 dB over the song) to +3-10 dB
at each event, with a look-ahead limiter (peaks -1.6 to -0.9 dBFS).

**bpy version:** studio.yml installs `bpy>=4.2,<5` on Python 3.11 (4.5.17 LTS today); this was written on 5.3.
`.github/workflows/town-check.yml` renders four sheets and a video on 4.5 on every push that touches the renderer, and
prints each tile's mean colour/saturation: identical to 5.3 to the third decimal (shower sheet, 7 tiles).

**Still open:** faces have one expression (the kit's texture); no foley for walking crowds; the voice path is still
only exercised in Actions (no Kokoro here; the timing change is covered by tests only); grey towers still dominate
the wide payoff shots of the flood stories.

## 6. Third pass (2026-12-02, evening): voice-over, expressions, hook framing

Dylan on the town3 samples: "way closer but could still be improved"; "what if town should have the voice over".
- **Voice-over on every video** (knob fixed to on; nightly.yaml retires `voice: off` stock). The narrator reads the
  premise over the first steps (they do not wait for it), a short line per step where it fits (`say:` lines in
  whatif.txt for 14 stories whose labels do not read aloud, e.g. "0:10" or "week 1: 1 m"), and the payoff. Mix:
  phone-speaker EQ + 3:1 compression on the voice, -9.5 LUFS (-16 dipped the clip ~5 dB under the loud masters; measured on the CI samples, the voice now stands ~6-8 dB over the ducked bed), song -10 dB with the singer muted, effects -8 dB and no
  effect-ducking of the bed while the voice speaks.
- **Frame 0** was ~70 % empty plaza in "drive safe". Now the opening shot frames the hero and the premise's thing:
  over the hero's shoulder and tilted up at the falling car, or three-quarter on the hero where it happens, at 12-15°
  elevation so the town is behind; flood/snow/grow are already under way at frame 0.
- **Payoffs** pulled in (10 m + 1.05 x the subject's size, was 24 m + 2.2 x, then +55 %), and offices round the square
  cut to 45 % (towers 10 % at ring 4-6): the crowd, the pile, the water fill the frame and the houses read.
- **Expressions**: the kit draws one calm face; decals on the head's front (wide eyes + O mouth, grin) are shown by
  the pose. The reaction shot in rain/stack stories is from in front at 4.8 m with the hero at a corner 11 m from the
  pile (from the pile's side the camera ended up inside the cars).
- Voiced samples render in Actions (town-check.yml `voiced` job, Kokoro exactly as studio.yml installs it) and are
  put on the lowpoly-kit release as `town-check-N.mp4`, which a session can fetch with `gh api` (Actions artifact
  zips redirect to a blob host the session proxy blocks).

## 7. Music-industry jokes (2026-12-06): the page becomes a music-making and music-marketing page

Dylan: "make what if town better... about music marketing and producing with common jokes of the two... like what if
u got paid for every stream on a song, and it keeps going up but at the end says 'you're still broke'." The audience
we want is musicians, producers and fans: the people most likely to stay for the Close Quarters song under every video.

**Why these jokes work** (text sources; TikTok/IG/Reddit pages themselves cannot be read from here):
- Benign violation ([McGraw, Benign Violation Theory](https://leeds-faculty.colorado.edu/mcgrawp/PDF/Benign_Violation_Theory.html)):
  humour happens when something threatens how the world should work *and* feels safe, at once. Musicians' pain points
  (pay, gatekeepers, endless revisions) are the violation; a toy town makes them safe. So: relatable pain, pushed to an
  absurd extreme (the what-if format's escalation), landed with a deadpan flip that admits the pain was real.
- The jokes that recur in producer meme pages and forums are the industry's real frictions, each with a true fact
  under it, which is why they get shared ("this is me"):
  - **Streaming pays fractions of a cent.** TuneCore (2026): "$0.003 to $0.005 per stream", $4.37 per 1,000
    ([TuneCore](https://www.tunecore.com/how-much-does-spotify-pay)). The biggest service pays no recording royalty for a
    track under 1,000 streams in the previous 12 months (since April 2024; Spotify, *Track monetization eligibility*,
    support.spotify.com/artists). → `perstream`, `minimum`, `ego`, `forfree`, `momstreams`.
  - **"Exposure."** "Artist dies of exposure" goes back to a 1996 Usenet quip "every year, thousands of people die of
    exposure" ([Quote Investigator](https://quoteinvestigator.com/2016/10/08/exposure/)). → `exposure` (snow).
  - **The car test.** A standard mixing check, and a standard joke because cars lie: "you cannot really trust what you
    hear, particularly in modern cars" ([Sound On Sound](https://www.soundonsound.com/sound-advice/7-reasons-not-check-your-mixes-car)). → `cartest`.
  - **Loudness war.** Streaming turns loud masters down: "We adjust tracks to -14 dB LUFS... Negative gain is applied
    to louder masters" (Spotify, *Loudness normalization*, support.spotify.com/artists). → `loud` (the speaker grows, then
    the app shrinks it back).
  - **Client notes.** "Make it pop" means "it needs to be more exciting"; "just a few small changes" means everything
    changes ([Ashore](https://ashoreapp.com/client-feedback-translation/)). → `makeitpop`, `final` (`mix_final_FINAL_v7`), `tweak`.
  - **Gear acquisition syndrome.** Dissatisfaction, desire, "research", purchase, guilt, acceptance, relapse
    ([MusicRadar](https://www.musicradar.com/news/7-stages-of-gear-acquisition-syndrome)). → `gear`, `guitars`, `plugins` ("you used the stock EQ").
  - **Paid promotion and bought numbers.** Services that guarantee streams "often rely on fraudulent tactics" that can
    mean "withheld royalties, deleted streams, or even permanent removal" ([eMastered help, on Spotify's warning](https://help.emastered.com/hc/en-us/articles/40187219034509-Spotify-s-Warning-About-Risky-Promotion-Services-and-Artificial-Streaming)).
    → `guaranteed`, `bought` ("100,000 followers. 4 likes.").
  - **Type beats, release day, the algorithm, snippets, pre-saves, collabs, sample packs, ghost producers, unsold
    vinyl, phones at shows**: the everyday rest of it ([type beats](https://www.musicradar.com/news/what-are-type-beats);
    Friday is the global release day since 2015, [Wikipedia](https://en.wikipedia.org/wiki/Global_Release_Day)).
- Musicians reach people by being funny and relatable online ("if you want to go viral on TikTok, you have to be okay
  with sometimes looking silly", [ManyChat](https://manychat.com/blog/how-to-create-viral-moments-why-musicians-need-to-lean-into-internet-culture)).
- Hashtags: Instagram caps a post at **5** since December 2025 and says targeted tags beat generic ones
  ([Business Today](https://www.businesstoday.in/technology/news/story/no-more-hashtag-stuffing-instagram-limits-hashtag-usage-to-just-5-per-reel-and-post-507444-2025-12-19));
  #producerproblems has ~199 k posts and travels with #producerlife, #musicproducer, #producermemes, #bedroomproducer
  ([Display Purposes](https://displaypurposes.com/hashtags/hashtag/producerproblems)); a mix of 1-2 broad and 2-3 niche
  tags is the usual advice ([Unison](https://unison.audio/music-production-hashtags/)). We use `#producerlife
  #musicproducer #indieartist #musicindustry #whatif`.

**Built:**
1. A new bank (`studio/lowpoly/whatif.txt`, 36 stories); the 34 general ones are retired to `whatif_general.txt`
   (kept, not drawn). Rules of the bank: money on screen is real money ($0.004 a stream, tested), punch up at
   situations never at people, no named artists/labels/platforms/brands, no asks.
2. A **counter** rule: a billboard in the square (bulbs on top) counts up a step at a time (rolling numbers,
   `board: ${v:,.0f} | earned`) while coins, cash or phones pile up in front; at the payoff it turns red with the
   `end:` words ("$800 / each, split five ways"; "$0.00"; "taken down"). Its shots are square on to the board.
3. **Props** made of boxes and cylinders (the furniture kit is ASCII FBX, which Blender cannot import): coins, cash,
   vinyl, speakers, guitars, phones, headphones, software boxes, a record-label tower (kit skyscraper + a lit
   RECORDS sign), a bedroom-studio desk (monitor with an arrangement of coloured clips, speakers, keyboard;
   `set: studio`). New subjects for grow, rain and stack; `clone crowd` (strangers, not copies of you).
4. The hero is a producer: **headphones** on (and on every copy of you); a **slump** pose (head down, flat mouth)
   for the deadpan.
5. **The flip** (`flip: shrink | gone`): at the payoff what the rule built shrinks away (one coin left: "you're still
   broke"; the speaker back to a toy; the crowd gone), with a falling slide-whistle.
6. **The hush**: 0.4 s before the payoff the song stops on a record scratch and the step label clears, then the payoff
   lands with the narrator. Coins clink, the counter's steps go "cha-ching".
7. Narration: `say_payoff:` spells out what the voice should read ("eight hundred dollars"); the last step line ends
   before the hush.

## 8. "In this town…" cold-open intro (2026-12-10, trial)

Dylan: "what if town should probably try in this town intros." The account is `what.if.town`, so the town itself is
the brand; "in this town…" is its signature. Rather than show the premise flat from frame 0, `intro: town` opens on a
big centred **"in this town…"** card over the first second (the low-poly town already moving behind it), then
cross-fades it out as the premise rises to its usual spot at the top and the step pills start. It's an open loop: the
card promises the town's rule and the premise pays it off a beat later, which is the kind of 0-3 s hook the conversion
research (see [[playbooks/conversion-2026-12]]) wants most. The narrator opens on "in this town… " then reads the
premise, so sound and card land together.

Shipped as an **A/B** (`intro` knob, town 1 : none 2 in `town_video.py`) so we can read it against the no-intro look
before dialling up — `intro: none` is the old premise-from-frame-0 cover, untouched. The cold open moves the thumbnail
(frame 0) from the premise to "in this town…"; if the no-intro arm keeps winning on retention we drop the weight back
to 0, if the intro wins we raise it. Pills and the premise only appear once the card clears (`i >= intro_end`, 1 s), so
the first second is the card alone. Caption is still the premise (unchanged). Check 3-4 nights of `render-lowpoly_stories-*`
view/retention before changing the weight.

## 10. The town with one law (2026-12-23): what the viral ones do, second by second, and style `townlaw`

Dylan, the fourth time: "I think we need to still improve what if town these are still sub par compared to what actually goes viral."

**What was watched and what was not.** Chrome was not connected and the video sites are closed to a cloud session, so the big
"In this town" videos themselves were NOT watched: their views, lengths and plots come from pages about them. Two reels Dylan
uploaded were stepped through a frame a second; the "1 trillion times heavier" reel was measured on 12-16 (styles.md, escalate).

| video | views | length | what is known |
|---|---|---|---|
| larpniverse, everybody goes out partying except me (Nov 13) | 112.9M on Dec 18 | ~75 s | one rule, one exception, a kid practising alone, a breath ("huss") on every bounce that people repeat, he wins, a one-line answer |
| Gneef, You get 1,000,000 steps | 36.9M | - | a number everybody has, running down |
| synelite1, In this town everybody huss | 27.0M | - | the same chant, somebody else's story |
| Gneef, Old Souls | 17M | ~172 s | one rule about a birthday |
| everyone is playing GTA 6 except me | 13.9M | - | everybody, except me |
| larpniverse, Showers cost millions | 12.5M | - | a price on something daily |
| bellhollow.stories, missing posters | 10.7M | - | the horror version |
| PetersGang, Angel Boys vs Demon Girls | 9M | 90-100 s | - |
| BloxyRiddles, Walking alone is deadly | 8.0M | - | - |
| "1 trillion times heavier" (sent by Dylan) | 47K likes | 48 s | one question, a counter always climbing, a bigger physical reaction every 5-8 s |
| nightadvisory, Mom caught me (uploaded by Dylan) | unknown | 100 s | WATCHED: first person, 5 places, 11 cuts, big acting (Mom fills the frame, eyes, arms up), a joke on every line, saturated night light, ends on a choice |
| puffinontt, From the Start (uploaded by Dylan) | unknown | 54 s | WATCHED: ~14 places in 50 s, whips between them, the last picture is the first |

Sources: [atlascloud](https://www.atlascloud.ai/blog/tips/huss-huss-huss) (view counts, Dec 18),
[slapclip](https://slapclip.com/blog/huss-huss-huss-meme-explained) (the plot), [Know Your Meme](https://knowyourmeme.com/memes/huss-huss-huss-in-this-town-everybody-goes-out-partying-except-me),
[fableclip](https://fableclip.com/blog/how-to-make-in-this-town-roblox-videos) (rule, roll call, "but me", the town watching, the flip),
[townrule](https://townrule.com/guides/in-this-world-roblox-stories/). The craft numbers (a cut every 1-2 s, ~3.5 words a second) are one
tool maker's, unsourced: [tryclico](https://tryclico.com/blog/how-to-make-roblox-story-videos).

**Ours that morning** (`complain`, 22.3 s, 73 words, 3.3 a second): two linked rules (complaints raise gravity, kind words lower it);
people standing on one street in most shots, a kitchen, the sky; nothing breaks for good; faces small and calm; the last line
("beautiful view") is a mood, and the last picture is not the first.

**The five differences, by weight, and what closed them**
1. *The idea.* Theirs: a rule you could repeat to a friend, and who it is unfair to. Ours needed explaining. Now: "every jump goes twice
   as high as your last one", shown on six beats while it is said, then somebody gets the hiccups.
2. *Escalation with a cost to everybody.* Now: a ceiling, the doctor's ceiling, a crater, the whole town in the air, the Moon.
3. *Roll call and places.* Now: 19 shots, 11 settings, 1.8 s a shot; Mom on a rope, a basketball team at 0:0 in year 12.
4. *A sound people repeat.* Now: "Hic!", on the beat, four times, always meaning the same thing.
5. *Acting, and a last line that lands.* Now: faces with whites, brows and mouths, squash and stretch, held reactions; Blue's 0 is over
   his head from the first second; "Wait for me!", 1 ft, "Hic!", cut to the first hop.
Not closed: their length (60-100 s) and their characters' familiarity; whether it is watched, which only posting tells.

**Premises weighed**
| premise | verdict |
|---|---|
| every jump is twice your last one + the hiccups | **made**: understood in a second, doubles past anything you would guess, lands on beats, loops |
| blow out a candle, a star goes out; the last star is the sun | written (`candles`): the best twist, quieter pictures |
| give back double what you borrow | written (`pencil`): two stubborn brothers |
| a yawn is a year's sleep | written (`yawn`): yawns really do spread to the viewer |
| when people clap for you, you grow | written (`clap`): undone by an insult |
| a sneeze swaps two people | funny, hard to follow without knowing the faces |
| your shadow is an hour late | a picture, not a story |
| secrets get heavy | near a weight counter: out |
| laugh and you float | we have two gravity stories |
| everybody gets one million steps | is somebody else's video |
| doors open somewhere else on Tuesdays | no stakes, no end |
| whoever is last to leave a room stops existing | dark, needs a second sentence |

**The rules for writing one** are at the top of studio/townlaw_stories.py.

**The record as the rule** (2026-12-23). Dylan: "make sure some of the in this town videos are very focused on the music etc like it becomes
important to the plot". Measured first, written second:
| moment | how clear it is | story |
|---|---|---|
| Myth of Sisyphus: no drums from 113.12 s, a roll at 126.04, the kit at 127.17 | the drum stem falls ~30 dB; below 120 Hz the mix falls ~20 dB | **drummer**, made |
| Talk: the bass arrives at 15.1 s | the bass stem goes from about -70 to -30 dB | **bass**, staged; a phone speaker plays little of it, so everything under 150 Hz is cut before the drop and the picture goes from grey to colour on it |
| Talk: no voice from 96.65 to 102.38 s | digital silence in the stem, back loud | **freeze**, staged |
| Hair of the Dog: the voice ends at 119.9 s, the rest at about 121 | the song's own end | **parts**, staged: a clock ticks in the quiet, so that it is a room and not a broken file |
| Passage (Waiting): no drums 84.2 to 93.4 s | the drums sit ~25 dB under the rest: nobody would hear them stop | dropped |
